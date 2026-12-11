# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS BIOS normalizer.

ASUS servers generally follow standard Redfish for BIOS.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS BIOS areas that may need overrides:
- Attributes normalization (ASUS may use different attribute names)
- AttributeRegistry mapping
"""

from typing import Any, Dict

from .base import BaseBiosNormalizer


class ASUSBiosNormalizer(BaseBiosNormalizer):
    """ASUS BIOS normalizer.

    Extend this class when ASUS-specific BIOS quirks are found.
    Common areas that may need overrides:
    - Attributes dictionary normalization
    - AttributeRegistry string mapping
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        return m
