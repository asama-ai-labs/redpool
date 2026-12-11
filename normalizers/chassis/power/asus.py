# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS Chassis Power normalizer.

ASUS servers generally follow standard Redfish for Power resources.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS power areas that may need overrides:
- Power supply manufacturer normalization (ASUS may use "ASUSTeK Computer Inc.")
- Input/output wattage field mapping
- Power capacity derivation from model/InputRanges
- Status value normalization (ASUS may use different Health/State values)
"""

from typing import Any, Dict, List

from ...types import NormalizationContext
from .base import BasePowerNormalizer


class ASUSPowerNormalizer(BasePowerNormalizer):
    """ASUS Power normalizer.

    Extend this class when ASUS-specific power quirks are found.
    Common areas that may need overrides:
    - Power supply manufacturer strings
    - PowerInputWatts/LastPowerOutputWatts field mapping
    - PowerCapacityWatts derivation from InputRanges or Model
    - Status health state normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example: override PowerSupplies normalization
        # m["PowerSupplies"] = _normalize_power_supplies_asus
        return m


def _normalize_power_supplies_asus(ctx: NormalizationContext) -> List[Dict[str, Any]]:
    """ASUS-specific PowerSupplies normalization (placeholder for future quirks).

    Example quirks to handle when discovered:
    - ASUS may report power output under a different field name
    - ASUS PSU Status.Health may use non-standard values
    - ASUS may need PowerCapacityWatts derived from InputRanges
    """
    # Currently just use base normalization
    from .base import normalize_power_supplies

    return normalize_power_supplies(ctx)
