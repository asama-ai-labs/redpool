# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS processor normalizer.

ASUS servers (RS/ESC/GPU series) generally follow standard Redfish for processors.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS processor areas that may need overrides:
- Manufacturer string normalization (ASUS may use "ASUSTeK Computer Inc.")
- Model/PartNumber derivation from ASUS-specific naming
- BaseSpeedMHz derivation from OEM fields
"""

from typing import Any, Dict

from .base import BaseProcessorNormalizer


class ASUSProcessorNormalizer(BaseProcessorNormalizer):
    """ASUS processor normalizer.

    Extend this class when ASUS-specific processor quirks are found.
    Common areas that may need overrides:
    - Manufacturer string normalization
    - Model/PartNumber derivation from ASUS-specific naming
    - BaseSpeedMHz derivation from OEM fields
    """

    def field_map(self) -> Dict[str, Any]:
        mapping = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # mapping["Manufacturer"] = lambda ctx: "ASUSTeK Computer Inc."
        return mapping
