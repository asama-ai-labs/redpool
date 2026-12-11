# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Unit tests for Cisco Fan normalizer (Chassis/Fans)."""

from normalizers import NormalizationContext, evaluate
from normalizers.registry import get_resource_entry


def test_cisco_fan_normalizer_registered():
    """Cisco fan normalizer is registered and reachable via canonical vendor."""
    entry = get_resource_entry("Chassis/Fans")
    assert entry is not None
    cisco_normalizer = entry.for_vendor("Cisco")
    assert cisco_normalizer is not entry.base
    assert cisco_normalizer.__class__.__name__ == "CiscoFanNormalizer"


def test_cisco_fan_normalizer_basic_output():
    """Cisco fan normalizer produces expected base fields."""
    raw = {
        "@odata.id": "/redfish/v1/Chassis/1/ThermalSubsystem/Fans/Fan1",
        "Id": "Fan1",
        "Name": "Fan 1",
        "Status": {"State": "Enabled", "Health": "OK"},
        "SpeedPercent": 50,
        "Location": {"PartLocation": {"ServiceLabel": "FAN_1"}},
        "Manufacturer": "Cisco Systems, Inc.",
        "Model": "UCS-FAN-M5",
        "PartNumber": "N20-FAN5",
        "SerialNumber": "SN123456",
        "PhysicalContext": "Chassis",
    }

    entry = get_resource_entry("Chassis/Fans")
    assert entry is not None
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        resource_path="/redfish/v1/Chassis/1/ThermalSubsystem/Fans/Fan1",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)

    # Check basic structure
    assert result["@odata.type"] == "#Fan.v1_5_2.Fan"
    assert result["Id"] == "Fan1"
    # Name prefers ServiceLabel from Location.PartLocation
    assert result["Name"] == "FAN_1"
    assert result["SpeedPercent"] == 50
    assert result["Manufacturer"] == "Cisco Systems, Inc."
    assert result["Model"] == "UCS-FAN-M5"
    assert result["PartNumber"] == "N20-FAN5"
    assert result["SerialNumber"] == "SN123456"
    assert result["PhysicalContext"] == "Chassis"
    assert result["Status"]["Health"] == "OK"


def test_cisco_fan_name_fallback_to_name():
    """Fan Name falls back to Name field when no ServiceLabel."""
    raw = {
        "@odata.id": "/redfish/v1/Chassis/1/ThermalSubsystem/Fans/Fan1",
        "Id": "Fan1",
        "Name": "Fan 1",
        "Status": {"State": "Enabled", "Health": "OK"},
    }

    entry = get_resource_entry("Chassis/Fans")
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        resource_path="/redfish/v1/Chassis/1/ThermalSubsystem/Fans/Fan1",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)
    assert result["Name"] == "Fan 1"


def test_cisco_fan_name_fallback_to_id():
    """Fan Name falls back to Id when no Name or ServiceLabel."""
    raw = {
        "@odata.id": "/redfish/v1/Chassis/1/ThermalSubsystem/Fans/Fan1",
        "Id": "Fan1",
        "Status": {"State": "Enabled", "Health": "OK"},
    }

    entry = get_resource_entry("Chassis/Fans")
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        resource_path="/redfish/v1/Chassis/1/ThermalSubsystem/Fans/Fan1",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)
    assert result["Name"] == "Fan1"
