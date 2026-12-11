# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Unit tests for Cisco Thermal normalizer."""

from normalizers import NormalizationContext, evaluate
from normalizers.registry import get_resource_entry


def test_cisco_thermal_normalizer_registered():
    """Cisco thermal normalizer is registered and reachable via canonical vendor."""
    entry = get_resource_entry("Chassis/Thermal")
    assert entry is not None
    cisco_normalizer = entry.for_vendor("Cisco")
    assert cisco_normalizer is not entry.base
    assert cisco_normalizer.__class__.__name__ == "CiscoThermalNormalizer"


def test_cisco_thermal_normalizer_basic_output():
    """Cisco thermal normalizer produces expected base fields."""
    raw = {
        "@odata.id": "/redfish/v1/Chassis/1/Thermal",
        "Id": "Thermal",
        "Name": "Thermal",
        "Fans": [
            {
                "FanName": "Fan 1",
                "CurrentReading": 1200,
                "ReadingUnits": "RPM",
                "Status": {"State": "Enabled", "Health": "OK"},
            },
            {
                "FanName": "Fan 2 Tach",
                "CurrentReading": 1300,
                "ReadingUnits": "RPM",
                "Status": {"State": "Enabled", "Health": "OK"},
            },
        ],
        "Temperatures": [
            {
                "Name": "CPU1 Temp",
                "ReadingCelsius": 45,
                "Status": {"State": "Enabled", "Health": "OK"},
            }
        ],
        "Redundancy": [],
        "Status": {"State": "Enabled", "Health": "OK"},
    }

    entry = get_resource_entry("Chassis/Thermal")
    assert entry is not None
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        resource_path="/redfish/v1/Chassis/1/Thermal",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)

    # Check basic structure
    assert result["@odata.type"] == "#Thermal.v1_7_3.Thermal"
    assert result["Id"] == "Thermal"
    assert result["Name"] == "Thermal"

    # Check fans are normalized
    fans = result["Fans"]
    assert len(fans) == 2
    # Fan name cleanup: "Fan 2 Tach" -> "Fan 2"
    assert fans[0]["Name"] == "Fan 1"
    assert fans[0]["FanName"] == "Fan 1"
    assert fans[1]["Name"] == "Fan 2"
    assert fans[1]["FanName"] == "Fan 2"
    assert fans[0]["Reading"] == 1200
    assert fans[1]["Reading"] == 1300

    # Check temperatures
    temps = result["Temperatures"]
    assert len(temps) == 1
    assert temps[0]["Name"] == "CPU1 Temp"
    assert temps[0]["ReadingCelsius"] == 45

    # Check Status normalization
    assert result["Status"]["Health"] == "OK"
    assert result["Status"]["State"] == "Enabled"


def test_cisco_thermal_status_fallback_to_healthrollup():
    """Thermal Status uses HealthRollup when Health is missing."""
    raw = {
        "@odata.id": "/redfish/v1/Chassis/1/Thermal",
        "Fans": [],
        "Temperatures": [],
        "Status": {"State": "Enabled", "HealthRollup": "Warning"},
    }

    entry = get_resource_entry("Chassis/Thermal")
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        resource_path="/redfish/v1/Chassis/1/Thermal",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)
    assert result["Status"]["Health"] == "Warning"


def test_cisco_thermal_fan_reading_fallback_to_reading():
    """Fan Reading falls back to 'Reading' when 'CurrentReading' is absent."""
    raw = {
        "@odata.id": "/redfish/v1/Chassis/1/Thermal",
        "Fans": [
            {
                "FanName": "Fan 1",
                "Reading": 1500,  # No CurrentReading
                "ReadingUnits": "RPM",
            }
        ],
        "Temperatures": [],
    }

    entry = get_resource_entry("Chassis/Thermal")
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        resource_path="/redfish/v1/Chassis/1/Thermal",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)
    fans = result["Fans"]
    assert len(fans) == 1
    assert fans[0]["Reading"] == 1500
