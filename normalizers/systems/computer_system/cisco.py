# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC ComputerSystem normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for ComputerSystem.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS ComputerSystem areas that may need overrides:
- Manufacturer/Model normalization
- ProcessorSummary/MemorySummary enrichment
- PCIeDevices link promotion from OEM
- Links structure for gofish compatibility
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseComputerSystemNormalizer


class CiscoComputerSystemNormalizer(BaseComputerSystemNormalizer):
    """Cisco UCS/CIMC ComputerSystem normalizer.

    Extend this class when Cisco-specific ComputerSystem quirks are found.
    Common areas that may need overrides:
    - Manufacturer string normalization
    - Model/PartNumber/SKU normalization
    - ProcessorSummary status rollup from Cisco-specific fields
    - PCIeDevices link from OEM
    - BIOS link path canonicalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # m["Manufacturer"] = lambda ctx: "Cisco Systems, Inc."
        # m["PCIeDevices"] = _cisco_pcie_devices
        return m


def _cisco_pcie_devices(ctx: NormalizationContext) -> Any:
    """Cisco-specific PCIeDevices link promotion (placeholder for future quirks).

    Example: Cisco may place PCIe devices under Oem.Cisco.Links.PCIeDevices
    """
    from .base import _pcie_devices

    return _pcie_devices(ctx)
