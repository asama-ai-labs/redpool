# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC Chassis Power normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for Power resources.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS power areas that may need overrides:
- Power supply manufacturer normalization (Cisco may use "Cisco Systems, Inc.")
- Input/output wattage field mapping
- Power capacity derivation from model/InputRanges
- Status value normalization (Cisco may use different Health/State values)
"""

from typing import Any, Dict, List

from ...types import NormalizationContext
from .base import BasePowerNormalizer


class CiscoPowerNormalizer(BasePowerNormalizer):
    """Cisco UCS/CIMC Power normalizer.

    Extend this class when Cisco-specific power quirks are found.
    Common areas that may need overrides:
    - Power supply manufacturer strings
    - PowerInputWatts/LastPowerOutputWatts field mapping
    - PowerCapacityWatts derivation from InputRanges or Model
    - Status health state normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example: override PowerSupplies normalization
        # m["PowerSupplies"] = _normalize_power_supplies_cisco
        return m


def _normalize_power_supplies_cisco(ctx: NormalizationContext) -> List[Dict[str, Any]]:
    """Cisco-specific PowerSupplies normalization (placeholder for future quirks).

    Example quirks to handle when discovered:
    - Cisco may report power output under a different field name
    - Cisco PSU Status.Health may use non-standard values
    - Cisco may need PowerCapacityWatts derived from InputRanges
    """
    # Currently just use base normalization
    from .base import normalize_power_supplies

    return normalize_power_supplies(ctx)
