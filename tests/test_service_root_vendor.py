# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ServiceRoot.Vendor is optional and nullable; neither may break metadata."""

import pytest
from redfish.rest.v1 import RestRequest, StaticRestResponse

from redpool.proxy import RedfishProxy

_PRODUCT = "PowerEdge R740"


class _Client:
    def __init__(self, root):
        self.root = root

    def get(self, path, args=None, headers=None):
        return StaticRestResponse(
            restreq=RestRequest(path, method="GET"),
            Status=200,
            Headers={"Content-Type": "application/json"},
            Content=self.root,
        )


@pytest.mark.parametrize(
    "fields, expected",
    [
        ({"Vendor": "Dell"}, "Dell"),
        ({"Vendor": None, "Oem": {"Dell": {}}}, "Dell"),
        ({"Vendor": "", "Oem": {"Dell": {}}}, "Dell"),
        ({"Oem": {"Dell": {}}}, "Dell"),
        ({"Vendor": None}, "unknown"),
        ({"Vendor": None, "Oem": None}, "unknown"),
        ({"Oem": {}}, "unknown"),
    ],
)
def test_vendor_resolution(fields, expected):
    client = _Client({"Product": _PRODUCT, **fields})
    metadata = RedfishProxy()._extract_server_metadata("https://bmc.example", client)
    assert metadata is not None
    assert metadata.vendor == expected
    assert metadata.model == _PRODUCT
