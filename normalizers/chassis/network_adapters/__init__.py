# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Register NetworkAdapter normalizers."""

from ...registry import register_base, register_collection, register_resource
from . import (
    hpe_chassis_network_rewrite,  # noqa: F401 — HPE Chassis↔BaseNetworkAdapter rewrite
)
from .base import COLLECTION_MAPPING, BaseNetworkAdapterNormalizer
from .asus import ASUSChassisNetworkAdapterNormalizer
from .cisco import CiscoChassisNetworkAdapterNormalizer
from .dell import DellChassisNetworkAdapterNormalizer
from .hpe import HPEChassisNetworkAdapterNormalizer
from .lenovo import LenovoChassisNetworkAdapterNormalizer

register_base("Chassis/NetworkAdapters", BaseNetworkAdapterNormalizer())
_asus_na = ASUSChassisNetworkAdapterNormalizer()
register_resource("Chassis/NetworkAdapters", "ASUS", _asus_na)
_cisco_na = CiscoChassisNetworkAdapterNormalizer()
register_resource("Chassis/NetworkAdapters", "Cisco", _cisco_na)
_dell_na = DellChassisNetworkAdapterNormalizer()
register_resource("Chassis/NetworkAdapters", "Dell", _dell_na)
_hpe_na = HPEChassisNetworkAdapterNormalizer()
register_resource("Chassis/NetworkAdapters", "HPE", _hpe_na)
_lnv_na = LenovoChassisNetworkAdapterNormalizer()
register_resource("Chassis/NetworkAdapters", "Lenovo", _lnv_na)
register_collection("Chassis/NetworkAdapters", COLLECTION_MAPPING)
