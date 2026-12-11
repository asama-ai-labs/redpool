# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Unit tests for Cisco Memory DIMM normalizer."""

from normalizers import NormalizationContext, evaluate
from normalizers.registry import get_resource_entry


def test_cisco_memory_normalizer_registered():
    """Cisco memory normalizer is registered and reachable via canonical vendor."""
    entry = get_resource_entry("Systems/Memory")
    assert entry is not None
    cisco_normalizer = entry.for_vendor("Cisco")
    assert cisco_normalizer is not entry.base
    assert cisco_normalizer.__class__.__name__ == "CiscoMemoryNormalizer"


def test_cisco_memory_normalizer_basic_output():
    """Cisco memory normalizer produces expected base fields."""
    raw = {
        "@odata.id": "/redfish/v1/Systems/1/Memory/DIMM_A1",
        "Id": "DIMM_A1",
        "Name": "DIMM A1",
        "CapacityMiB": 32768,
        "Manufacturer": "Samsung",
        "PartNumber": "M393A4K40BB2-CTD  ",
        "SerialNumber": "12345678",
        "MemoryDeviceType": "DDR4",
        "MemoryType": "DRAM",
        "BaseModuleType": "RDIMM",
        "OperatingSpeedMhz": 2666,
        "AllowedSpeedsMHz": [2133, 2400, 2666],
        "DataWidthBits": 64,
        "BusWidthBits": 72,
        "RankCount": 2,
        "ErrorCorrection": "MultiBitECC",
        "DeviceLocator": "DIMM_A1",
        "DeviceID": "0x0001",
        "MemoryMedia": ["DRAM"],
        "Status": {"State": "Enabled", "Health": "OK"},
    }

    entry = get_resource_entry("Systems/Memory")
    assert entry is not None
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        model="UCS C240 M5",
        resource_path="/redfish/v1/Systems/1/Memory/DIMM_A1",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)

    # Check basic structure
    assert result["@odata.type"] == "#Memory.v1_20_0.Memory"
    assert result["Id"] == "DIMM_A1"
    assert result["Name"] == "DIMM A1"
    assert result["CapacityMiB"] == 32768
    assert result["Manufacturer"] == "Samsung Electronics Co., Ltd."
    # PartNumber should be stripped (HPE-style padding)
    assert result["PartNumber"] == "M393A4K40BB2-CTD"
    assert result["SerialNumber"] == "12345678"
    assert result["MemoryDeviceType"] == "DDR4"
    assert result["BaseModuleType"] == "RDIMM"
    assert result["OperatingSpeedMhz"] == 2666
    assert result["DataWidthBits"] == 64
    assert result["BusWidthBits"] == 72
    assert result["RankCount"] == 2
    assert result["ErrorCorrection"] == "MultiBitECC"
    assert result["DeviceLocator"] == "DIMM_A1"
    assert result["DeviceID"] == "0x0001"
    assert result["MemoryMedia"] == ["DRAM"]
    assert result["Status"]["Health"] == "OK"

    # Check Oem.Redpool has EccBits derived from bus/data width
    oem = result["Oem"]
    assert "Redpool" in oem
    assert oem["Redpool"]["EccBits"] == 8  # 72 - 64 = 8 (DDR4)


def test_cisco_memory_ecc_bits_ddr5():
    """EccBits derived correctly for DDR5 (half the delta)."""
    raw = {
        "@odata.id": "/redfish/v1/Systems/1/Memory/DIMM_A1",
        "Id": "DIMM_A1",
        "CapacityMiB": 32768,
        "MemoryDeviceType": "DDR5",
        "DataWidthBits": 64,
        "BusWidthBits": 80,  # DDR5: 80 - 64 = 16, /2 = 8
    }

    entry = get_resource_entry("Systems/Memory")
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        resource_path="/redfish/v1/Systems/1/Memory/DIMM_A1",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)
    oem = result["Oem"]
    assert "Redpool" in oem
    assert oem["Redpool"]["EccBits"] == 8  # (80 - 64) / 2 = 8


def test_cisco_memory_part_number_stripping():
    """PartNumber trailing whitespace is stripped (HPE-style)."""
    raw = {
        "@odata.id": "/redfish/v1/Systems/1/Memory/DIMM_A1",
        "Id": "DIMM_A1",
        "PartNumber": "  M393A4K40BB2-CTD  \t\n",
    }

    entry = get_resource_entry("Systems/Memory")
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        resource_path="/redfish/v1/Systems/1/Memory/DIMM_A1",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)
    assert result["PartNumber"] == "M393A4K40BB2-CTD"


def test_cisco_memory_missing_fields_behavior():
    """Missing string fields: Name is None, others use _str_or_empty (empty string)."""
    raw = {
        "@odata.id": "/redfish/v1/Systems/1/Memory/DIMM_A1",
        "Id": "DIMM_A1",
        # No Name, SerialNumber, DeviceLocator, DeviceID
    }

    entry = get_resource_entry("Systems/Memory")
    cisco_normalizer = entry.for_vendor("Cisco")

    ctx = NormalizationContext(
        data=raw,
        client=None,
        logger=None,
        config={},
        vendor="Cisco",
        resource_path="/redfish/v1/Systems/1/Memory/DIMM_A1",
    )

    result = evaluate(cisco_normalizer.field_map(), ctx)
    # Name returns raw value (None when missing)
    assert result["Name"] is None
    # SerialNumber, DeviceLocator, DeviceID use _str_or_empty -> empty string
    assert result["SerialNumber"] == ""
    assert result["DeviceLocator"] == ""
    assert result["DeviceID"] == ""
