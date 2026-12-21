# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

import json
from unittest.mock import Mock

import pytest

from normalizers.systems.computer_system.hpe import expand_system_response_hpe
from redpool.cache import InMemoryCache
from redpool.proxy import RedfishProxy, ServerMetadata
from redpool.redfish_client import _static_response_for_get

SYSTEM = "/redfish/v1/Systems/1"
CARDS = "/redfish/v1/Chassis/1/PCIeDevices"

DEVICES = [{"@odata.id": f"{SYSTEM}/PCIeDevices/{i}"} for i in (1, 2)]
FUNCTIONS = [{"@odata.id": f"{SYSTEM}/PCIeDevices/{i}/PCIeFunctions/1"} for i in (1, 2)]
COLLECTIONS = [f"{CARDS}/{i}/PCIeFunctions" for i in (1, 2)]
LINKS_ONLY = {"PCIeFunctions": FUNCTIONS}
COUNT_ONLY = {"PCIeFunctions@odata.count": 2}
BOTH = {**LINKS_ONLY, **COUNT_ONLY}


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("?$select=PCIeDevices", {}),
        ("?$select=PCIeDevices,PCIeFunctionsFoo", {}),
        ("?%24select=Name%2CPCIeDevices", {}),
        ("?$select=PCIeDevices&$select=Name", {}),
        ("", BOTH),
        ("?$select=", BOTH),
        ("?$select=*", BOTH),
        ("?$select=PCIeDevices,PCIeFunctions", LINKS_ONLY),
        ("?$select=PCIeDevices,PCIeFunctions/Name", LINKS_ONLY),
        ("?$select=PCIeDevices&$select=PCIeFunctions%40odata.count", COUNT_ONLY),
    ],
)
def test_device_selection_controls_function_requests(query, expected):
    documents = {
        CARDS: {"Members": [{"@odata.id": f"{CARDS}/{i}"} for i in (1, 2)]},
        **{path: {"Members": [{"@odata.id": f"{path}/1"}]} for path in COLLECTIONS},
    }
    client = Mock()
    client.get.side_effect = lambda path, *_: _static_response_for_get(
        path, (json.dumps(documents[path]), None)
    )
    system = {
        "PCIeDevices": [{"@odata.id": f"{SYSTEM}/PCIeDevices"}],
        "Links": {"Chassis": [{"@odata.id": "/redfish/v1/Chassis/1"}]},
    }

    result = expand_system_response_hpe(system, SYSTEM + query, client)

    assert result["PCIeDevices"] == DEVICES
    assert [call.args[0] for call in client.get.call_args_list] == (
        [CARDS, *COLLECTIONS] if expected else [CARDS]
    )
    assert {
        k: v for k, v in result.items() if k.startswith("PCIeFunctions")
    } == expected


@pytest.fixture(params=[False, True], ids=["endpoint", "fixed"])
def hpe_proxy(request, monkeypatch):
    cards = [f"{CARDS}/{i}" for i in (1, 2)]
    documents = {
        SYSTEM: {
            "@odata.id": SYSTEM,
            "@odata.type": "#ComputerSystem.v1_10_0.ComputerSystem",
            "Id": "1",
            "Name": "Computer System",
            "Links": {"Chassis": [{"@odata.id": "/redfish/v1/Chassis/1"}]},
            "Oem": {
                "Hpe": {"Links": {"PCIDevices": {"@odata.id": f"{SYSTEM}/PCIDevices"}}}
            },
        },
        CARDS: {
            "@odata.id": CARDS,
            "@odata.type": "#PCIeDeviceCollection.PCIeDeviceCollection",
            "Members": [{"@odata.id": path} for path in cards],
        },
        **{
            path: {
                "@odata.id": path,
                "@odata.type": "#PCIeFunctionCollection.PCIeFunctionCollection",
                "Members": [{"@odata.id": f"{path}/1"}],
            }
            for path in COLLECTIONS
        },
    }
    seen = []

    def get(path, *_, **__):
        key = path if path in documents else path.partition("?")[0].rstrip("/")
        seen.append(key)
        if key not in documents:
            return Mock(status=404, text="", dict={}, getheader=lambda _: None)
        return _static_response_for_get(path, (json.dumps(documents[key]), None))

    client = Mock(base_url="https://bmc.example.com")
    client.get_base_url.return_value = client.base_url
    client.get.side_effect = get
    meta = ServerMetadata(
        hostname="bmc.example.com", vendor="HPE", model="ProLiant DL360 Gen10"
    )
    proxy = RedfishProxy()
    proxy.objecttype_cache = InMemoryCache(ttl_seconds=60)
    if request.param:
        args = {"backend_client": client, "server_metadata": meta}
    else:
        monkeypatch.setattr(proxy, "_get_client_for_request", lambda *_: (client, meta))
        args = {"redfish_endpoint": client.base_url}

    def read(query):
        body, _, status, norm, _ = proxy.proxy_request(SYSTEM + query, **args)
        assert (status, norm) == (200, "normalized")
        return body

    return documents, seen, read


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("?$select=PCIeDevices", {}),
        ("?$select=PCIeDevices/Name", {}),
        ("?$select=PCIeDevices,PCIeFunctions/Name", LINKS_ONLY),
        ("?$select=PCIeDevices,PCIeFunctions%2FName", LINKS_ONLY),
        ("/?$select=PCIeDevices,PCIeFunctions", LINKS_ONLY),
        ("?$select=PCIeDevices,PCIeFunctions@odata.count", COUNT_ONLY),
        ("?$expand=Links/Chassis", BOTH),
        ("?$select=PCIeDevices,*", BOTH),
    ],
)
def test_proxy_hpe_pcie_requests(hpe_proxy, query, expected):
    _, seen, read = hpe_proxy
    body = read(query)
    assert body["PCIeDevices"] == DEVICES
    assert [p for p in seen if "/PCI" in p] == (
        [CARDS, *COLLECTIONS] if expected else [CARDS]
    )
    assert {k: v for k, v in body.items() if k.startswith("PCIeFunctions")} == expected


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("?$select=PCIeFunctions", LINKS_ONLY),
        ("?$select=PCIeFunctions%2FName", LINKS_ONLY),
        ("?$select=PCIeFunctions%40odata.count", COUNT_ONLY),
        ("?$select=PCIeFunctions&$select=PCIeFunctions@odata.count", BOTH),
    ],
)
def test_selected_functions_without_devices(hpe_proxy, query, expected):
    _, seen, read = hpe_proxy
    body = read(query)
    assert {k: v for k, v in body.items() if not k.startswith("@odata.")} == expected
    assert [p for p in seen if "/PCI" in p] == [CARDS, *COLLECTIONS]


def test_nested_selection_does_not_hide_the_system_chassis(hpe_proxy):
    documents, seen, read = hpe_proxy
    chassis = "/redfish/v1/Chassis/7"
    cards = f"{chassis}/PCIeDevices"
    documents[SYSTEM]["Links"]["Chassis"] = [{"@odata.id": chassis}]
    documents[cards] = {"Members": [{"@odata.id": f"{cards}/2"}]}
    functions = f"{cards}/2/PCIeFunctions"
    documents[functions] = {"Members": [{"@odata.id": f"{functions}/1"}]}

    body = read("?$select=Links/ManagedBy,PCIeFunctions")
    assert body["PCIeFunctions"] == [FUNCTIONS[1]]
    assert CARDS not in seen
    assert "Chassis" not in body.get("Links", {})


@pytest.mark.parametrize("query", ["", "?$select=PCIeDevices,*"])
@pytest.mark.parametrize(
    "native", [[], [{"@odata.id": f"{SYSTEM}/PCIeDevices/2/PCIeFunctions/9"}]]
)
def test_preserves_native_function_membership(hpe_proxy, query, native):
    documents, seen, read = hpe_proxy
    documents[SYSTEM].update(
        {"PCIeFunctions": native, "PCIeFunctions@odata.count": len(native)}
    )

    body = read(query)

    assert body["PCIeFunctions"] == native
    assert body["PCIeFunctions@odata.count"] == len(native)
    assert not any("/PCIeFunctions" in path for path in seen)


@pytest.mark.parametrize("query", ["?$select=*", "?$select=Name,*"])
def test_wildcard_without_pcie_fields_respects_proxy_projection(hpe_proxy, query):
    _, seen, read = hpe_proxy
    body = read(query)
    assert not any(key.startswith("PCIe") for key in body)
    assert not any("/PCI" in path for path in seen)


@pytest.mark.parametrize("failure", ["missing", "short", "wrong-device"])
def test_partial_chassis_functions_keep_devices_without_total(hpe_proxy, failure):
    documents, _, read = hpe_proxy
    if failure == "missing":
        del documents[COLLECTIONS[1]]
    elif failure == "short":
        documents[COLLECTIONS[1]]["Members@odata.count"] = 2
    else:
        documents[COLLECTIONS[1]]["Members"] = documents[COLLECTIONS[0]]["Members"]

    body = read("")
    assert body["PCIeDevices"] == DEVICES
    assert body["PCIeFunctions"] == []
    assert "PCIeFunctions@odata.count" not in body


def test_mixed_blank_chassis_members_preserve_known_devices(hpe_proxy):
    documents, seen, read = hpe_proxy
    documents[CARDS]["Members"].append({"@odata.id": ""})
    body = read("")
    assert body["PCIeDevices"] == DEVICES
    assert "PCIeFunctions@odata.count" not in body
    assert [p for p in seen if "/PCI" in p] == [CARDS]


@pytest.mark.parametrize("failure", [None, "missing-number", "missing-row"])
def test_oem_devices_and_functions_share_one_walk(hpe_proxy, failure):
    documents, seen, read = hpe_proxy
    documents[CARDS]["Members"] = [{"@odata.id": ""}] if failure else []
    oem = f"{SYSTEM}/PCIDevices"
    rows = [f"{oem}/{i}" for i in (1, 2, 3)]
    documents[oem] = {"Members": [{"@odata.id": row} for row in rows]}
    for row, bus, number in zip(rows, (1, 2, 1), (3, 0, 0)):
        documents[row] = {"BusNumber": bus, "DeviceNumber": 0, "FunctionNumber": number}
    if failure == "missing-number":
        del documents[rows[-1]]["FunctionNumber"]
    elif failure == "missing-row":
        del documents[rows[-1]]

    body = read("")
    assert [p for p in seen if "/PCI" in p] == [CARDS, oem, *rows]
    assert body["PCIeDevices"] == (
        DEVICES
        if failure != "missing-row"
        else [*DEVICES, {"@odata.id": f"{SYSTEM}/PCIeDevices/3"}]
    )
    if failure:
        assert body["PCIeFunctions"] == []
        assert "PCIeFunctions@odata.count" not in body
    else:
        assert body["PCIeFunctions"] == [
            FUNCTIONS[0],
            {"@odata.id": f"{SYSTEM}/PCIeDevices/1/PCIeFunctions/2"},
            FUNCTIONS[1],
        ]
        assert body["PCIeFunctions@odata.count"] == 3
