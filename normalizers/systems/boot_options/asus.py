# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS BootOption normalizer.

ASUS servers generally follow standard Redfish for BootOptions.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS BootOption areas that may need overrides:
- UefiDevicePath normalization
- RelatedItem link normalization
"""

from typing import Any, Dict

from .base import BaseBootOptionNormalizer


class ASUSBootOptionNormalizer(BaseBootOptionNormalizer):
    """ASUS BootOption normalizer.

    Extend this class when ASUS-specific BootOption quirks are found.
    Common areas that may need overrides:
    - UefiDevicePath format normalization
    - RelatedItem link canonicalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        return m
