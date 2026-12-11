# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS LogEntry normalizer.

ASUS servers generally follow standard Redfish for LogEntries.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS LogEntry areas that may need overrides:
- Oem.ASUS fields promotion to standard fields or Oem.Redpool
- MessageId/Severity mapping
- EntryType normalization
"""

from typing import Any, Dict

from .base import BaseLogEntryNormalizer


class ASUSLogEntryNormalizer(BaseLogEntryNormalizer):
    """ASUS LogEntry normalizer.

    Extend this class when ASUS-specific LogEntry quirks are found.
    Common areas that may need overrides:
    - apply_oem_branch for Oem.ASUS fields
    - MessageId/Severity/EntryType normalization
    """

    def apply_oem_branch(
        self,
        key: str,
        branch: Dict[str, Any],
        out: Dict[str, Any],
        redpool: Dict[str, Any],
    ) -> None:
        if key == "ASUS":
            # Handle ASUS-specific OEM fields when discovered
            # Example: redpool["ASUSEventCode"] = branch.get("EventCode")
            pass
        # Default: flat redpool copy
        from .v161 import oem_branch_to_redpool_props

        redpool.update(oem_branch_to_redpool_props(branch))
