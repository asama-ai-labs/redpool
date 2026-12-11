# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC BIOS normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for BIOS.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS BIOS areas that may need overrides:
- Attributes normalization (Cisco may use different attribute names)
- AttributeRegistry mapping
"""

from typing import Any, Dict

from .base import BaseBiosNormalizer


class CiscoBiosNormalizer(BaseBiosNormalizer):
    """Cisco UCS/CIMC BIOS normalizer.

    Extend this class when Cisco-specific BIOS quirks are found.
    Common areas that may need overrides:
    - Attributes dictionary normalization
    - AttributeRegistry string mapping
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        return m
