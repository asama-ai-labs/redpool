# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC Chassis Drive normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for Chassis Drives.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS drive areas that may need overrides:
- Drive manufacturer normalization (infer from Model when BMC reports generic)
- PartNumber cleanup
- FailurePredicted mapping from Cisco OEM fields
- MediaType/Protocol normalization
"""

from typing import Any, Dict, Optional

from ...types import NormalizationContext
from .base import BaseChassisDriveNormalizer, drive_field_map


class CiscoChassisDriveNormalizer(BaseChassisDriveNormalizer):
    """Cisco UCS/CIMC Chassis Drive normalizer.

    Extend this class when Cisco-specific drive quirks are found.
    Common areas that may need overrides:
    - Manufacturer inference from Model
    - PartNumber cleanup
    - FailurePredicted from OEM fields
    """

    def field_map(self) -> Dict[str, Any]:
        m = drive_field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # m["Manufacturer"] = _cisco_drive_manufacturer
        # m["PartNumber"] = _cisco_drive_part_number
        # m["FailurePredicted"] = _cisco_failure_predicted
        return m


def _cisco_drive_manufacturer(ctx: NormalizationContext) -> Optional[str]:
    """Cisco-specific drive manufacturer (placeholder for future quirks)."""
    from .base import _drive_manufacturer

    return _drive_manufacturer(ctx)


def _cisco_drive_part_number(ctx: NormalizationContext) -> Any:
    """Cisco-specific drive PartNumber (placeholder for future quirks)."""
    from .base import drive_part_number

    return drive_part_number(ctx)


def _cisco_failure_predicted(ctx: NormalizationContext) -> Any:
    """Cisco-specific FailurePredicted from OEM (placeholder for future quirks).

    Example: Cisco may report failure prediction under Oem.Cisco.DrivePredictFailure
    """
    return ctx.data.get("FailurePredicted")
