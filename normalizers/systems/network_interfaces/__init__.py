# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Register NetworkInterface normalizers."""

from ...registry import register_base, register_collection, register_resource
from .base import COLLECTION_MAPPING, BaseNetworkInterfaceNormalizer
from .asus import ASUSNetworkInterfaceNormalizer
from .cisco import CiscoNetworkInterfaceNormalizer

register_base("Systems/NetworkInterfaces", BaseNetworkInterfaceNormalizer())
register_resource("Systems/NetworkInterfaces", "ASUS", ASUSNetworkInterfaceNormalizer())
register_resource("Systems/NetworkInterfaces", "Cisco", CiscoNetworkInterfaceNormalizer())
register_collection("Systems/NetworkInterfaces", COLLECTION_MAPPING)
