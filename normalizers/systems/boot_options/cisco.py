# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC BootOption normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for BootOptions.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS BootOption areas that may need overrides:
- UefiDevicePath normalization
- RelatedItem link normalization
"""

from typing import Any, Dict

from .base import BaseBootOptionNormalizer


class CiscoBootOptionNormalizer(BaseBootOptionNormalizer):
    """Cisco UCS/CIMC BootOption normalizer.

    Extend this class when Cisco-specific BootOption quirks are found.
    Common areas that may need overrides:
    - UefiDevicePath format normalization
    - RelatedItem link canonicalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        return m
