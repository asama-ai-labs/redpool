# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS processor normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for processors.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.
"""

from typing import Any, Dict

from .base import BaseProcessorNormalizer


class CiscoProcessorNormalizer(BaseProcessorNormalizer):
    """Cisco UCS processor normalizer.

    Extend this class when Cisco-specific processor quirks are found.
    Common areas that may need overrides:
    - Manufacturer string normalization (Cisco may use "Cisco Systems, Inc.")
    - Model/PartNumber derivation from Cisco-specific naming
    - BaseSpeedMHz derivation from OEM fields
    """

    def field_map(self) -> Dict[str, Any]:
        mapping = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # mapping["Manufacturer"] = lambda ctx: "Cisco Systems, Inc."
        return mapping
