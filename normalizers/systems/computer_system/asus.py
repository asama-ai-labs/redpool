# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS ComputerSystem normalizer.

ASUS servers generally follow standard Redfish for ComputerSystem.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS ComputerSystem areas that may need overrides:
- Manufacturer/Model normalization
- ProcessorSummary/MemorySummary enrichment
- PCIeDevices link promotion from OEM
- Links structure for gofish compatibility
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseComputerSystemNormalizer


class ASUSComputerSystemNormalizer(BaseComputerSystemNormalizer):
    """ASUS ComputerSystem normalizer.

    Extend this class when ASUS-specific ComputerSystem quirks are found.
    Common areas that may need overrides:
    - Manufacturer string normalization
    - Model/PartNumber/SKU normalization
    - ProcessorSummary status rollup from ASUS-specific fields
    - PCIeDevices link from OEM
    - BIOS link path canonicalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # m["Manufacturer"] = lambda ctx: "ASUSTeK Computer Inc."
        # m["PCIeDevices"] = _asus_pcie_devices
        return m


def _asus_pcie_devices(ctx: NormalizationContext) -> Any:
    """ASUS-specific PCIeDevices link promotion (placeholder for future quirks).

    Example: ASUS may place PCIe devices under Oem.ASUS.Links.PCIeDevices
    """
    from .base import _pcie_devices

    return _pcie_devices(ctx)
