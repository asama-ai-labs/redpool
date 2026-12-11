# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC LogEntry normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for LogEntries.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS LogEntry areas that may need overrides:
- Oem.Cisco fields promotion to standard fields or Oem.Redpool
- MessageId/Severity mapping
- EntryType normalization
"""

from typing import Any, Dict

from .base import BaseLogEntryNormalizer


class CiscoLogEntryNormalizer(BaseLogEntryNormalizer):
    """Cisco UCS/CIMC LogEntry normalizer.

    Extend this class when Cisco-specific LogEntry quirks are found.
    Common areas that may need overrides:
    - apply_oem_branch for Oem.Cisco fields
    - MessageId/Severity/EntryType normalization
    """

    def apply_oem_branch(
        self,
        key: str,
        branch: Dict[str, Any],
        out: Dict[str, Any],
        redpool: Dict[str, Any],
    ) -> None:
        if key == "Cisco":
            # Handle Cisco-specific OEM fields when discovered
            # Example: redpool["CiscoEventCode"] = branch.get("EventCode")
            pass
        # Default: flat redpool copy
        from .v161 import oem_branch_to_redpool_props

        redpool.update(oem_branch_to_redpool_props(branch))
