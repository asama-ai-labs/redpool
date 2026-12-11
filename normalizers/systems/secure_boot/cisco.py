# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC SecureBoot normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for SecureBoot.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS SecureBoot areas that may need overrides:
- SecureBootEnable/Mode value mapping
- SecureBootDatabases handling
"""

from typing import Any, Dict

from .base import BaseSecureBootNormalizer


class CiscoSecureBootNormalizer(BaseSecureBootNormalizer):
    """Cisco UCS/CIMC SecureBoot normalizer.

    Extend this class when Cisco-specific SecureBoot quirks are found.
    Common areas that may need overrides:
    - SecureBootEnable boolean/string mapping
    - SecureBootMode enum normalization
    - SecureBootDatabases link normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        return m
