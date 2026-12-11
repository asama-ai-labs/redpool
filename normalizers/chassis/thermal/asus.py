# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS Chassis Thermal normalizer.

ASUS servers generally follow standard Redfish for Thermal resources.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS thermal areas that may need overrides:
- Fan name cleanup (ASUS may use different naming conventions)
- Temperature sensor naming
- Status health state normalization
"""

from typing import Any, Dict, List

from ...types import NormalizationContext
from .base import BaseThermalNormalizer


class ASUSThermalNormalizer(BaseThermalNormalizer):
    """ASUS Thermal normalizer.

    Extend this class when ASUS-specific thermal quirks are found.
    Common areas that may need overrides:
    - Fan name cleanup (strip vendor-specific suffixes)
    - Temperature sensor naming standardization
    - Status Health/State normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # m["Fans"] = _normalize_fans_asus
        # m["Temperatures"] = _normalize_temperatures_asus
        return m


def _normalize_fans_asus(ctx: NormalizationContext) -> List[Dict[str, Any]]:
    """ASUS-specific fan normalization (placeholder for future quirks).

    Example quirks to handle when discovered:
    - ASUS may report fan names with vendor-specific suffixes
    - ASUS may use different field names for fan speed
    """
    # Currently just use base normalization
    from .base import _normalize_fans

    return _normalize_fans(ctx)


def _normalize_temperatures_asus(ctx: NormalizationContext) -> List[Dict[str, Any]]:
    """ASUS-specific temperature normalization (placeholder for future quirks)."""
    from .base import _normalize_temperatures

    return _normalize_temperatures(ctx)
