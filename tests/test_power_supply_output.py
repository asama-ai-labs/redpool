# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Tests for zero-watt and fallback LastPowerOutputWatts handling in power supply normalization."""

from __future__ import annotations

import logging
from typing import Any

import pytest

from normalizers import evaluate
from normalizers.chassis.power.base import normalize_power_supply
from normalizers.chassis.power.hpe import HPEPowerNormalizer
from normalizers.chassis.power.lenovo import _normalize_power_supplies_lenovo
from normalizers.types import NormalizationContext


@pytest.mark.parametrize(
    ("raw_psu", "expected"),
    [
        pytest.param(
            {"LastPowerOutputWatts": 0}, 0, id="primary-int-zero-fallback-missing"
        ),
        pytest.param(
            {"LastPowerOutputWatts": 0.0}, 0.0, id="primary-float-zero-fallback-missing"
        ),
        pytest.param(
            {"LastPowerOutputWatts": 0, "PowerOutputWatts": 250},
            0,
            id="primary-zero-fallback-positive",
        ),
        pytest.param(
            {"LastPowerOutputWatts": 0, "PowerOutputWatts": None},
            0,
            id="primary-zero-fallback-none",
        ),
        pytest.param(
            {"LastPowerOutputWatts": 120, "PowerOutputWatts": 0},
            120,
            id="primary-positive-fallback-zero",
        ),
        pytest.param(
            {"PowerOutputWatts": 150},
            150,
            id="primary-missing-fallback-positive",
        ),
        pytest.param(
            {"LastPowerOutputWatts": None, "PowerOutputWatts": 150},
            150,
            id="primary-none-fallback-positive",
        ),
        pytest.param(
            {"PowerOutputWatts": 0},
            0,
            id="primary-missing-fallback-zero",
        ),
        pytest.param(
            {"LastPowerOutputWatts": None, "PowerOutputWatts": 0},
            0,
            id="primary-none-fallback-zero",
        ),
        pytest.param({}, None, id="both-missing"),
        pytest.param(
            {"LastPowerOutputWatts": None, "PowerOutputWatts": None},
            None,
            id="both-none",
        ),
        pytest.param(
            {"LastPowerOutputWatts": 180, "PowerOutputWatts": 250},
            180,
            id="primary-positive-fallback-positive",
        ),
    ],
)
def test_normalize_power_supply_last_power_output_watts(
    raw_psu: dict[str, Any], expected: int | float | None
) -> None:
    out = normalize_power_supply(raw_psu)
    actual = out["LastPowerOutputWatts"]
    if expected is None:
        assert actual is None
    else:
        assert actual is not None
        assert type(actual) is type(expected)
        assert actual == expected


def test_hpe_power_normalizer_preserves_zero_watt_psu_readings() -> None:
    payload = {
        "@odata.id": "/redfish/v1/Chassis/1/Power",
        "@odata.type": "#Power.v1_3_0.Power",
        "Id": "Power",
        "Name": "PowerMetrics",
        "PowerSupplies": [
            {
                "@odata.id": "/redfish/v1/Chassis/1/Power#PowerSupplies/0",
                "MemberId": "0",
                "Name": "HpeServerPowerSupply",
                "Manufacturer": "DELTA",
                "Model": "P38995-B21",
                "SerialNumber": "SN-TEST-0001",
                "LastPowerOutputWatts": 0,
                "LineInputVoltage": 0,
                "PowerCapacityWatts": 0,
                "Oem": {"Hpe": {"BayNumber": 1, "HotplugCapable": False}},
                "Status": {"Health": "OK", "State": "Enabled"},
            },
            {
                "@odata.id": "/redfish/v1/Chassis/1/Power#PowerSupplies/1",
                "MemberId": "1",
                "Name": "HpeServerPowerSupply",
                "Manufacturer": "DELTA",
                "Model": "P38995-B21",
                "SerialNumber": "SN-TEST-0002",
                "LastPowerOutputWatts": 0,
                "LineInputVoltage": 0,
                "PowerCapacityWatts": 0,
                "Oem": {"Hpe": {"BayNumber": 2, "HotplugCapable": False}},
                "Status": {"Health": "Warning", "State": "UnavailableOffline"},
            },
        ],
    }
    ctx = NormalizationContext(
        data=payload,
        client=None,
        logger=logging.getLogger("test"),
        vendor="HPE",
        model="ProLiant DL385 Gen10 Plus",
        resource_path="/redfish/v1/Chassis/1/Power",
    )
    out = evaluate(HPEPowerNormalizer().field_map(), ctx)
    supplies = out["PowerSupplies"]
    assert len(supplies) == 2
    assert supplies[0]["Name"] == "PSU Bay 1"
    assert supplies[1]["Name"] == "PSU Bay 2"
    assert supplies[0]["LastPowerOutputWatts"] == 0
    assert supplies[1]["LastPowerOutputWatts"] == 0
    assert supplies[0]["LastPowerOutputWatts"] is not None
    assert supplies[1]["LastPowerOutputWatts"] is not None


def test_lenovo_power_normalizer_preserves_zero_and_clarifies_chassis_aggregate() -> (
    None
):
    ctx = NormalizationContext(
        data={
            "PowerSupplies": [
                {
                    "Name": "PSU1",
                    "LastPowerOutputWatts": 0,
                    "PowerOutputWatts": None,
                    "Manufacturer": "GREA",
                },
                {
                    "Name": "PSU2",
                    "LastPowerOutputWatts": 2285,
                    "PowerOutputWatts": 278,
                    "Manufacturer": "GREA",
                },
            ]
        },
        client=None,
        logger=logging.getLogger("test"),
        vendor="Lenovo",
        model="ThinkSystem SR680a V3",
    )
    out = _normalize_power_supplies_lenovo(ctx)
    assert out[0]["LastPowerOutputWatts"] == 0
    assert out[1]["LastPowerOutputWatts"] == 278
