# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Register BootOption normalizers."""

from ...registry import register_base, register_collection, register_resource
from .base import COLLECTION_MAPPING, BaseBootOptionNormalizer
from .asus import ASUSBootOptionNormalizer
from .cisco import CiscoBootOptionNormalizer

register_base("Systems/BootOptions", BaseBootOptionNormalizer())
register_resource("Systems/BootOptions", "ASUS", ASUSBootOptionNormalizer())
register_resource("Systems/BootOptions", "Cisco", CiscoBootOptionNormalizer())
register_collection("Systems/BootOptions", COLLECTION_MAPPING)
