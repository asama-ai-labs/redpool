# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS Chassis Drive normalizer.

ASUS servers generally follow standard Redfish for Chassis Drives.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS drive areas that may need overrides:
- Drive manufacturer normalization (infer from Model when BMC reports generic)
- PartNumber cleanup
- FailurePredicted mapping from ASUS OEM fields
- MediaType/Protocol normalization
"""

from typing import Any, Dict, Optional

from ...types import NormalizationContext
from .base import BaseChassisDriveNormalizer, drive_field_map


class ASUSChassisDriveNormalizer(BaseChassisDriveNormalizer):
    """ASUS Chassis Drive normalizer.

    Extend this class when ASUS-specific drive quirks are found.
    Common areas that may need overrides:
    - Manufacturer inference from Model
    - PartNumber cleanup
    - FailurePredicted from OEM fields
    """

    def field_map(self) -> Dict[str, Any]:
        m = drive_field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # m["Manufacturer"] = _asus_drive_manufacturer
        # m["PartNumber"] = _asus_drive_part_number
        # m["FailurePredicted"] = _asus_failure_predicted
        return m


def _asus_drive_manufacturer(ctx: NormalizationContext) -> Optional[str]:
    """ASUS-specific drive manufacturer (placeholder for future quirks)."""
    from .base import _drive_manufacturer

    return _drive_manufacturer(ctx)


def _asus_drive_part_number(ctx: NormalizationContext) -> Any:
    """ASUS-specific drive PartNumber (placeholder for future quirks)."""
    from .base import drive_part_number

    return drive_part_number(ctx)


def _asus_failure_predicted(ctx: NormalizationContext) -> Any:
    """ASUS-specific FailurePredicted from OEM (placeholder for future quirks).

    Example: ASUS may report failure prediction under Oem.ASUS.DrivePredictFailure
    """
    return ctx.data.get("FailurePredicted")
