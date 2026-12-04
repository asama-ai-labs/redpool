# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Tests for Lenovo Chassis Power per-PSU output watts (power/lenovo.py)."""

from __future__ import annotations

from normalizers.chassis.power.lenovo import _normalize_power_supplies_lenovo
from normalizers.types import NormalizationContext


def test_lenovo_power_supplies_use_power_output_when_last_is_chassis_aggregate():
    ctx = NormalizationContext(
        data={
            "PowerSupplies": [
                {
                    "Name": "PSU1",
                    "MemberId": "0",
                    "LastPowerOutputWatts": 2285,
                    "PowerOutputWatts": 278,
                    "PowerInputWatts": 300,
                    "Manufacturer": "GREA",
                },
                {
                    "Name": "PSU2",
                    "MemberId": "1",
                    "LastPowerOutputWatts": 2285,
                    "PowerOutputWatts": 321,
                    "PowerInputWatts": 342,
                    "Manufacturer": "GREA",
                },
            ]
        },
        client=None,
        logger=None,
        vendor="Lenovo",
        model="ThinkSystem_SR680a_V3_310",
    )
    out = _normalize_power_supplies_lenovo(ctx)
    assert len(out) == 2
    assert out[0]["LastPowerOutputWatts"] == 278
    assert out[1]["LastPowerOutputWatts"] == 321


def test_lenovo_power_supplies_keep_last_when_plausible_per_psu():
    ctx = NormalizationContext(
        data={
            "PowerSupplies": [
                {
                    "Name": "PSU1",
                    "LastPowerOutputWatts": 150,
                    "PowerOutputWatts": 140,
                    "Manufacturer": "GREA",
                },
            ]
        },
        client=None,
        logger=None,
        vendor="Lenovo",
    )
    out = _normalize_power_supplies_lenovo(ctx)
    assert out[0]["LastPowerOutputWatts"] == 150


def _sr630_v2_ctx(supplies, power_control=None, model="ThinkSystem SR630 V2"):
    data = {"PowerSupplies": supplies}
    if power_control is not None:
        data["PowerControl"] = power_control
    return NormalizationContext(
        data=data, client=None, logger=None, vendor="Lenovo", model=model
    )


def _psu(name, last, output):
    return {
        "Name": name,
        "LastPowerOutputWatts": last,
        "PowerOutputWatts": output,
        "Manufacturer": "GREA",
    }


_SR630_V2_POWER_CONTROL = [
    {
        "PowerMetrics": {
            "AverageConsumedWatts": 324,
            "MinConsumedWatts": 307,
            "MaxConsumedWatts": 344,
        }
    }
]


def test_sr630_v2_nulls_last_when_it_is_the_chassis_total():
    ctx = _sr630_v2_ctx(
        [_psu("PSU1", 333, 171), _psu("PSU2", 333, 153)], _SR630_V2_POWER_CONTROL
    )
    out = _normalize_power_supplies_lenovo(ctx)
    assert [p["LastPowerOutputWatts"] for p in out] == [None, None]
    assert [p["PowerOutputWatts"] for p in out] == [171, 153]


def test_sr630_v2_nulls_last_near_the_sum_without_power_control():
    # 25% of the 324 W sum is 81 W: 400 W is inside, 410 W is not.
    ctx = _sr630_v2_ctx([_psu("PSU1", 400, 171), _psu("PSU2", 410, 153)])
    out = _normalize_power_supplies_lenovo(ctx)
    assert [p["LastPowerOutputWatts"] for p in out] == [None, 410]


def test_sr630_v2_nulls_last_inside_min_max_range_only():
    # 330 W is outside 25% of a 100 W sum, but inside the PowerControl range.
    ctx = _sr630_v2_ctx(
        [_psu("PSU1", 330, 60), _psu("PSU2", 330, 40)], _SR630_V2_POWER_CONTROL
    )
    out = _normalize_power_supplies_lenovo(ctx)
    assert [p["LastPowerOutputWatts"] for p in out] == [None, None]


def test_sr630_v2_keeps_last_that_is_a_plausible_per_supply_value():
    ctx = _sr630_v2_ctx(
        [_psu("PSU1", 170, 171), _psu("PSU2", 150, 153)], _SR630_V2_POWER_CONTROL
    )
    out = _normalize_power_supplies_lenovo(ctx)
    assert [p["LastPowerOutputWatts"] for p in out] == [170, 150]


def test_other_lenovo_models_still_copy_power_output_onto_last():
    ctx = _sr630_v2_ctx(
        [_psu("PSU1", 333, 171), _psu("PSU2", 333, 153)],
        _SR630_V2_POWER_CONTROL,
        model="ThinkSystem SR650 V2",
    )
    out = _normalize_power_supplies_lenovo(ctx)
    assert [p["LastPowerOutputWatts"] for p in out] == [171, 153]
