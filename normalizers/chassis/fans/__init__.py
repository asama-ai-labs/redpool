# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Register Fan normalizers (new-Redfish ThermalSubsystem model)."""

from ...registry import register_base, register_collection, register_resource
from .base import COLLECTION_MAPPING, BaseFanNormalizer
from .asus import ASUSFanNormalizer
from .cisco import CiscoFanNormalizer

register_base("Chassis/Fans", BaseFanNormalizer())
register_resource("Chassis/Fans", "ASUS", ASUSFanNormalizer())
register_resource("Chassis/Fans", "Cisco", CiscoFanNormalizer())
register_collection("Chassis/Fans", COLLECTION_MAPPING)
