# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC Chassis Thermal normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for Thermal resources.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS thermal areas that may need overrides:
- Fan name cleanup (Cisco may use different naming conventions)
- Temperature sensor naming
- Status health state normalization
"""

from typing import Any, Dict, List

from ...types import NormalizationContext
from .base import BaseThermalNormalizer


class CiscoThermalNormalizer(BaseThermalNormalizer):
    """Cisco UCS/CIMC Thermal normalizer.

    Extend this class when Cisco-specific thermal quirks are found.
    Common areas that may need overrides:
    - Fan name cleanup (strip vendor-specific suffixes)
    - Temperature sensor naming standardization
    - Status Health/State normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # m["Fans"] = _normalize_fans_cisco
        # m["Temperatures"] = _normalize_temperatures_cisco
        return m


def _normalize_fans_cisco(ctx: NormalizationContext) -> List[Dict[str, Any]]:
    """Cisco-specific fan normalization (placeholder for future quirks).

    Example quirks to handle when discovered:
    - Cisco may report fan names with vendor-specific suffixes
    - Cisco may use different field names for fan speed
    """
    # Currently just use base normalization
    from .base import _normalize_fans

    return _normalize_fans(ctx)


def _normalize_temperatures_cisco(ctx: NormalizationContext) -> List[Dict[str, Any]]:
    """Cisco-specific temperature normalization (placeholder for future quirks)."""
    from .base import _normalize_temperatures

    return _normalize_temperatures(ctx)
