# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""HPE Systems PCIeDevice normalization and function navigation."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from normalizers.systems.pci_devices.hpe import hpe_pcidevice_groups
from redpool.cache import InMemoryCache
from redpool.proxy import RedfishProxy, ServerMetadata
from redpool.redfish_client import _static_response_for_get
from redpool.schema_validator import validate_document
from scripts.mockup_server import mockup_redfish_client

_DL360 = (
    Path(__file__).resolve().parent.parent / "fixtures" / "HPE" / "ProLiant_DL360_Gen10"
)


@pytest.mark.parametrize("mixed", [True, False], ids=["chassis-and-oem", "oem-only"])
def test_oem_pcie_function_navigation(mixed):
    system = "/redfish/v1/Systems/1"
    cards = "/redfish/v1/Chassis/1/PCIeDevices"
    oem = f"{system}/PCIDevices"
    device = f"{system}/PCIeDevices/5"
    docs = {
        system: {"Links": {"Chassis": [{"@odata.id": "/redfish/v1/Chassis/1"}]}},
        cards: {"Members": [{"@odata.id": f"{cards}/191"}] if mixed else []},
        oem: {"Members": [{"@odata.id": f"{oem}/{i}"} for i in (5, 6)]},
    }
    for row, number in [(5, 3), (6, 0)]:
        docs[f"{oem}/{row}"] = {
            "@odata.id": f"{oem}/{row}",
            "@odata.type": "#HpeServerPciDevice.v2_0_0.HpeServerPciDevice",
            "Id": str(row),
            "Name": "Test adapter",
            "SegmentNumber": 0,
            "BusNumber": 2,
            "DeviceNumber": 0,
            "FunctionNumber": number,
        }

    seen = []

    def get(path, *args, **kwargs):
        seen.append(path)
        if path == f"{oem}/4":
            return Mock(status=503, dict={}, text="", getheader=lambda _: None)
        if path not in docs:
            return Mock(status=404, dict={}, text="", getheader=lambda _: None)
        return _static_response_for_get(path, (json.dumps(docs[path]), None))

    client = Mock(base_url="https://bmc.example.com")
    client.get_base_url.return_value = client.base_url
    client.get.side_effect = get
    meta = ServerMetadata(hostname="bmc.example.com", vendor="HPE", model="ProLiant")
    proxy = RedfishProxy()
    proxy.objecttype_cache = InMemoryCache(ttl_seconds=60)

    def read(path):
        body, _, status, *_ = proxy.proxy_request(
            path, backend_client=client, server_metadata=meta
        )
        assert status == 200
        assert body["@odata.id"] == path
        return body

    card = read(device)
    assert seen == [system, cards, f"{oem}/5"]
    collection = read(card["PCIeFunctions"]["@odata.id"])
    # The alias names one row. An OEM-only system groups the two ports
    # under their smallest Id and orders them by FunctionNumber.
    expected = [3] if mixed else [0, 3]
    assert collection["Members@odata.count"] == len(expected)
    for index, link in enumerate(collection["Members"], 1):
        assert link["@odata.id"] == f"{device}/PCIeFunctions/{index}"
        function = read(link["@odata.id"])
        assert function["FunctionId"] == expected[index - 1]
        assert function["Links"]["PCIeDevice"] == {"@odata.id": device}
    if mixed:
        docs[f"{cards}/191/Assembly"] = {"@odata.id": f"{cards}/191/Assembly"}
        read(f"{system}/PCIeDevices/191/Assembly")
        assert seen[-1] == f"{cards}/191/Assembly"
        del docs[f"{oem}/5"]["FunctionNumber"]
        assert "PCIeFunctions" not in read(device)
    else:
        # An unavailable row must not break the other card's function links.
        docs[oem]["Members"].insert(0, {"@odata.id": f"{oem}/4"})
        assert read(f"{device}/PCIeFunctions") == collection
        for index, number in enumerate(expected, 1):
            assert read(f"{device}/PCIeFunctions/{index}")["FunctionId"] == number


def test_missing_function_number_withholds_only_affected_group():
    oem = "/redfish/v1/Systems/1/PCIDevices"
    rows = {
        f"{oem}/5": {"BusNumber": 1, "FunctionNumber": 3},
        f"{oem}/6": {"BusNumber": 1},
        f"{oem}/7": {"BusNumber": 2, "FunctionNumber": 0},
    }
    client = Mock()
    client.get.side_effect = lambda path, *_: _static_response_for_get(
        path, (json.dumps(rows[path]), None)
    )
    collection = {"Members": [{"@odata.id": path} for path in rows]}
    groups, complete = hpe_pcidevice_groups(client, oem, collection=collection)
    assert not complete
    assert groups == {"5": [], "7": ["7"]}


@pytest.mark.requires_fixtures
def test_rewritten_systems_pcie_device_is_schema_valid() -> None:
    if not (_DL360 / "original").is_dir():
        pytest.skip("DL360 Gen10 fixture is unavailable")
    proxy = RedfishProxy()
    proxy.objecttype_cache = InMemoryCache(ttl_seconds=60)
    path = "/redfish/v1/Systems/1/PCIeDevices/192"
    meta = ServerMetadata(
        hostname="dl360.example.com",
        vendor="HPE",
        model="ProLiant DL360 Gen10",
    )
    with mockup_redfish_client(_DL360) as client:
        body, _meta, status, _norm, _headers = proxy.proxy_request(
            path,
            method="GET",
            redfish_endpoint=client.get_base_url(),
            backend_client=client,
            server_metadata=meta,
        )
    assert status == 200
    assert isinstance(body, dict)
    assert "Bifurcated" not in body
    assert "BusNumber" not in body
    assert "DeviceID" not in body
    assert "LocationString" not in body
    assert "VendorID" not in body
    assert body.get("DeviceType") != "Flexible LOM"
    assert body["Slot"]["Location"]["Info"] == "Embedded FlexibleLOM 1"
    assert "Redpool" not in body.get("Oem", {})
    assert "Hpe" not in body.get("Oem", {})
    result = validate_document(body)
    assert result.status == "valid", result.issues
