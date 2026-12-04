# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Lenovo Chassis Power: correct per-PSU DC output in embedded ``PowerSupplies``.

Some Lenovo BMCs set ``LastPowerOutputWatts`` on every supply to the chassis
aggregate (often matching ``PowerControl[0].PowerMetrics.AverageConsumedWatts``)
while ``PowerOutputWatts`` holds each PSU's DC output. The base normalizer
prefers a non-zero ``LastPowerOutputWatts``, which preserves the bogus value.
When ``LastPowerOutputWatts`` is much larger than ``PowerOutputWatts``, treat
``PowerOutputWatts`` as the per-supply reading and copy it onto
``LastPowerOutputWatts`` so collectors and clients see consistent per-PSU watts.

ThinkSystem SR630 V2 is handled separately (:func:`_lenovo_sr630_v2_null_chassis_total`).
Its capture shows every supply's ``LastPowerOutputWatts`` as one chassis sample (333 W) that
sits near the sum of the supplies' ``PowerOutputWatts`` (324 W, the same as
``PowerControl[0].PowerMetrics.AverageConsumedWatts``) and inside that block's Min/Max
range (307-344 W). ``LastPowerOutputWatts`` is nullable in the DMTF ``Power`` schema, and a
measurement is not the average the property describes, so for this model the value is set
to ``null`` instead of copying ``PowerOutputWatts`` onto it.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from ...types import NormalizationContext
from .base import BasePowerNormalizer, normalize_power_supply


_SR630_V2_MODEL_FOLD = "thinksystemsr630v2"
# Share of the summed per-supply output within which a supply's LastPowerOutputWatts is
# taken to be the chassis total, not that supply's own average.
_CHASSIS_TOTAL_TOLERANCE = 0.25


def _is_sr630_v2(model: str) -> bool:
    return re.sub(r"[^a-z0-9]", "", (model or "").lower()) == _SR630_V2_MODEL_FOLD


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _power_control_consumed_range(
    ctx: NormalizationContext,
) -> tuple[float, float] | None:
    """``(MinConsumedWatts, MaxConsumedWatts)`` of ``PowerControl[0]``, when both are numbers."""
    controls = ctx.data.get("PowerControl")
    if not isinstance(controls, list) or not controls:
        return None
    first = controls[0]
    metrics = first.get("PowerMetrics") if isinstance(first, dict) else None
    if not isinstance(metrics, dict):
        return None
    low = _number(metrics.get("MinConsumedWatts"))
    high = _number(metrics.get("MaxConsumedWatts"))
    if low is None or high is None:
        return None
    return low, high


def _lenovo_sr630_v2_null_chassis_total(
    supplies: List[Dict[str, Any]], ctx: NormalizationContext
) -> List[Dict[str, Any]]:
    """Set ``LastPowerOutputWatts`` to ``null`` where it is the chassis total (SR630 V2 only).

    A supply's value is the chassis total when it is within ``_CHASSIS_TOTAL_TOLERANCE`` of the
    sum of the supplies' ``PowerOutputWatts``, or inside ``PowerControl[0].PowerMetrics``
    ``[MinConsumedWatts, MaxConsumedWatts]`` when those exist.
    """
    outputs = [_number(x.get("PowerOutputWatts")) for x in supplies]
    total = sum(v for v in outputs if v is not None)
    consumed = _power_control_consumed_range(ctx)
    out: List[Dict[str, Any]] = []
    for item in supplies:
        last = _number(item.get("LastPowerOutputWatts"))
        if last is None:
            out.append(item)
            continue
        near_sum = total > 0 and abs(last - total) <= _CHASSIS_TOTAL_TOLERANCE * total
        in_range = consumed is not None and consumed[0] <= last <= consumed[1]
        if near_sum or in_range:
            item = {**item, "LastPowerOutputWatts": None}
        out.append(item)
    return out


def _lenovo_clarify_supply_output_watts(item: Dict[str, Any]) -> Dict[str, Any]:
    """If *LastPowerOutputWatts* looks like a repeated chassis total, use *PowerOutputWatts*."""
    last = item.get("LastPowerOutputWatts")
    po = item.get("PowerOutputWatts")
    if not isinstance(last, (int, float)) or not isinstance(po, (int, float)):
        return item
    if po <= 0 or last <= 0:
        return item
    # Per-PSU DC is on PowerOutputWatts; Last repeats chassis average (see SR680a).
    if last <= po * 1.5:
        return item
    out = dict(item)
    out["LastPowerOutputWatts"] = po
    return out


def _extend_psu_redpool_fru_from_lenovo(item: Dict[str, Any]) -> Dict[str, Any]:
    """Copy Oem.Lenovo.FruPartNumber into Oem.Redpool.FruPartNumber."""
    oem = item.get("Oem")
    if not isinstance(oem, dict):
        return item
    lnv = oem.get("Lenovo")
    if not isinstance(lnv, dict):
        return item
    fru = lnv.get("FruPartNumber")
    if not isinstance(fru, str) or not fru.strip():
        return item
    out = dict(item)
    oem_out = dict(oem)
    rp = oem_out.get("Redpool")
    rp_out = dict(rp) if isinstance(rp, dict) else {}
    rp_out["FruPartNumber"] = fru.strip()
    oem_out["Redpool"] = rp_out
    out["Oem"] = oem_out
    return out


def _normalize_power_supplies_lenovo(ctx: NormalizationContext) -> List[Dict[str, Any]]:
    raw = ctx.data.get("PowerSupplies") or []
    if not isinstance(raw, list) or not raw:
        prefetched = ctx.prefetched.get("PowerSupplies") if ctx.prefetched else None
        if isinstance(prefetched, list) and prefetched:
            raw = prefetched
        else:
            return []
    sr630_v2 = _is_sr630_v2(ctx.model)
    out: List[Dict[str, Any]] = []
    for x in raw:
        if not isinstance(x, dict):
            continue
        n = normalize_power_supply(x, ctx)
        if not sr630_v2:
            n = _lenovo_clarify_supply_output_watts(n)
        n = _extend_psu_redpool_fru_from_lenovo(n)
        out.append(n)
    if sr630_v2:
        out = _lenovo_sr630_v2_null_chassis_total(out, ctx)
    return out


def _power_supplies_count_lenovo(ctx: NormalizationContext) -> Any:
    supplies = _normalize_power_supplies_lenovo(ctx)
    return len(supplies) if supplies else ctx.data.get("PowerSupplies@odata.count")


class LenovoPowerNormalizer(BasePowerNormalizer):
    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        m["PowerSupplies"] = _normalize_power_supplies_lenovo
        m["PowerSupplies@odata.count"] = _power_supplies_count_lenovo
        return m
