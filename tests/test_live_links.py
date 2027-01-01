# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

import logging

from normalizers._shared.live_links import live_link_items
from normalizers.types import NormalizationContext


class FakeResponse:
    def __init__(self, status, body):
        self.status = status
        self.dict = body
        self._http_response = None


class FakeClient:
    def __init__(self, responses):
        self.responses = responses

    def get(self, path, args=None, headers=None):
        return self.responses.get(path, FakeResponse(404, {}))


def test_live_link_items_removes_unavailable_resources():
    first = "/redfish/v1/Drives/0"
    missing = "/redfish/v1/Drives/1"
    third = "/redfish/v1/Drives/2"

    items = [
        {"@odata.id": first},
        {"@odata.id": missing},
        {"@odata.id": third},
    ]

    client = FakeClient(
        {
            first: FakeResponse(200, {"Id": "0"}),
            third: FakeResponse(200, {"Id": "2"}),
        }
    )

    ctx = NormalizationContext(
        data={},
        client=client,
        logger=logging.getLogger("test"),
        vendor="Intel",
    )

    result = live_link_items(ctx, items)

    assert result == [
        {"@odata.id": first},
        {"@odata.id": third},
    ]


def test_live_link_items_returns_none_without_client():
    ctx = NormalizationContext(
        data={},
        client=None,
        logger=logging.getLogger("test"),
        vendor="Intel",
    )

    assert live_link_items(ctx, [{"@odata.id": "/redfish/v1/Drives/0"}]) is None


def test_live_link_items_returns_none_for_non_list():
    ctx = NormalizationContext(
        data={},
        client=FakeClient({}),
        logger=logging.getLogger("test"),
        vendor="Intel",
    )

    assert live_link_items(ctx, None) is None


def test_live_link_items_preserves_items_without_odata_id():
    ctx = NormalizationContext(
        data={},
        client=FakeClient({}),
        logger=logging.getLogger("test"),
        vendor="Intel",
    )

    items = [
        {"Name": "Drive without link"},
        {"@odata.id": ""},
    ]

    assert live_link_items(ctx, items) == items
