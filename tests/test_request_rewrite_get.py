# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""GET requests served through a request-rewrite rule (issue #37).

They must match the rule regardless of the query string, honor ``$select``,
pass through upstream headers, and report normalizer failures.
"""

import json
import logging
from unittest.mock import MagicMock

import pytest

from normalizers.request_rewrites import RequestRewriteRule
from redpool import metrics
from redpool import proxy as proxy_mod
from redpool.proxy import RedfishProxy, ServerMetadata

HPE = ServerMetadata(hostname="bmc", vendor="HPE", model="ProLiant DL380 Gen10")


def _response(body, headers=None):
    r = MagicMock()
    r._http_response = None
    r.status = 200
    r.dict = body
    r.text = json.dumps(body)
    hdrs = {"content-type": "application/json", **(headers or {})}
    lowered = {k.lower(): v for k, v in hdrs.items()}
    r.getheader = lambda h: lowered.get(h.lower())
    return r


def _hpe_client(seen):
    """A fake HPE BMC: PCIe devices live under Chassis, storage under SmartStorage."""
    client = MagicMock()
    client.base_url = "https://bmc"
    client.get_base_url.return_value = "https://bmc"

    def get(path, args=None, headers=None):
        seen.append(path)
        clean = path.split("?", 1)[0]
        if clean == "/redfish/v1/Systems/1":
            body = {"Links": {"Chassis": [{"@odata.id": "/redfish/v1/Chassis/1"}]}}
        elif clean == "/redfish/v1/Chassis/1/PCIeDevices":
            body = {
                "@odata.id": clean,
                "Name": "PCIe Devices",
                "Members": [{"@odata.id": "/redfish/v1/Chassis/1/PCIeDevices/1"}],
            }
        elif clean == "/redfish/v1/Systems/1/SmartStorage":
            body = {"@odata.id": clean}
        elif clean.startswith("/redfish/v1/Systems/1/Storage"):
            body = {
                "@odata.id": "/redfish/v1/Systems/1/Storage",
                "Name": "NativeStorage",
                "Members": [],
            }
        else:
            body = {"@odata.id": clean, "Name": "Dev1", "Id": "1"}
        return _response(body, {"ETag": 'W/"abc"', "Retry-After": "5"})

    client.get.side_effect = get
    return client


def _get(path, client):
    proxy = RedfishProxy()
    body, _, status, norm, headers = proxy.proxy_request(
        path, method="GET", backend_client=client, server_metadata=HPE
    )
    return body, status, norm, headers


def test_select_on_rewritten_collection_matches_unfiltered_document():
    full, _, _, _ = _get("/redfish/v1/Systems/1/PCIeDevices", _hpe_client([]))
    seen: list = []
    body, status, norm, _ = _get(
        "/redfish/v1/Systems/1/PCIeDevices?$select=Name", _hpe_client(seen)
    )
    assert status == 200 and norm == "normalized"
    # $select names properties of the members, so the collection itself stays whole.
    assert body["Members"] == full["Members"]
    assert body["Name"] == full["Name"]
    assert body["@odata.type"] == full["@odata.type"]
    # The query does not reach the BMC on the rewritten path.
    assert not any("?" in p for p in seen)


def test_query_string_does_not_skip_hpe_smartstorage_rewrite():
    full, _, _, _ = _get("/redfish/v1/Systems/1/Storage", _hpe_client([]))
    seen: list = []
    body, status, _, _ = _get(
        "/redfish/v1/Systems/1/Storage?$select=Members", _hpe_client(seen)
    )
    assert status == 200
    # Served by the HPE SmartStorage rewrite, not by the BMC's native Storage.
    assert any(p.startswith("/redfish/v1/Systems/1/SmartStorage") for p in seen)
    assert not any(p.startswith("/redfish/v1/Systems/1/Storage") for p in seen)
    assert body["Members"] == full["Members"]
    assert body["@odata.type"] == full["@odata.type"]


def test_rewritten_get_passes_upstream_headers():
    _, _, _, headers = _get("/redfish/v1/Systems/1/PCIeDevices", _hpe_client([]))
    assert headers.get("ETag") == 'W/"abc"'
    assert headers.get("Retry-After") == "5"


def _fake_rule_proxy(monkeypatch, normalize):
    """Proxy whose only rewrite rule maps /redfish/v1/Fake/1 to /redfish/v1/Real/1."""
    rule = RequestRewriteRule(
        vendor="HPE",
        matches=lambda p: p.startswith("/redfish/v1/Fake"),
        get_backend_path=lambda p: p.replace("Fake", "Real"),
        get_response_rewrite=lambda p: ("/redfish/v1/Real", "/redfish/v1/Fake"),
        should_normalize_single=lambda p, b: True,
    )
    seen_paths: list = []

    def fake_get_request_rewrite(vendor, path, client=None):
        seen_paths.append(path)
        if not rule.matches(path):
            return None
        return (
            rule.get_backend_path(path),
            "/redfish/v1/Real",
            "/redfish/v1/Fake",
            rule,
        )

    monkeypatch.setattr(proxy_mod, "get_request_rewrite", fake_get_request_rewrite)
    proxy = RedfishProxy()
    monkeypatch.setattr(proxy, "get_normalizer_for_path", lambda p, c=None: object())
    monkeypatch.setattr(proxy, "normalize_redfish_response", normalize)
    proxy.logger = logging.getLogger("test_request_rewrite_get")

    client = MagicMock()
    client.base_url = "https://bmc"
    client.get_base_url.return_value = "https://bmc"
    client.get.side_effect = lambda path, args=None, headers=None: _response(
        {"@odata.id": "/redfish/v1/Real/1", "Name": "r", "Id": "1"}
    )
    return proxy, client, seen_paths


def _error_count():
    total = 0.0
    for family in metrics.NORMALIZATION_ERRORS.collect():
        for sample in family.samples:
            if sample.name.endswith("_total"):
                total += sample.value
    return total


def _error_path_patterns():
    return {
        sample.labels.get("path_pattern")
        for family in metrics.NORMALIZATION_ERRORS.collect()
        for sample in family.samples
        if sample.name.endswith("_total") and sample.value
    }


def test_rewrite_rule_sees_path_without_query(monkeypatch):
    proxy, client, seen_paths = _fake_rule_proxy(
        monkeypatch, lambda **kw: kw["response_data"]
    )
    body, _, status, _, _ = proxy.proxy_request(
        "/redfish/v1/Fake/1?$select=Name",
        method="GET",
        backend_client=client,
        server_metadata=HPE,
    )
    assert status == 200
    assert seen_paths == ["/redfish/v1/Fake/1"]
    assert body == {"@odata.id": "/redfish/v1/Fake/1", "Name": "r"}


def test_normalizer_failure_on_rewrite_is_logged_and_counted(monkeypatch, caplog):
    def boom(**kw):
        raise ValueError("bad payload")

    proxy, client, _ = _fake_rule_proxy(monkeypatch, boom)
    before = _error_count()
    with caplog.at_level(logging.ERROR, logger="test_request_rewrite_get"):
        body, _, status, norm, _ = proxy.proxy_request(
            "/redfish/v1/Fake/1",
            method="GET",
            backend_client=client,
            server_metadata=HPE,
        )
    assert status == 200
    assert norm == "passthrough"
    assert body["@odata.id"] == "/redfish/v1/Fake/1"
    assert _error_count() == pytest.approx(before + 1)
    assert "Normalization failed for /redfish/v1/Fake/1" in caplog.text
    # The metric carries a bounded pattern, not the resource path, so every instance
    # of the same resource counts against one series.
    assert "/redfish/v1/{id}/{id}" in _error_path_patterns()
