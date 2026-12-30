# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""The ``path_pattern`` metric label stays bounded as resources come and go."""

import normalizers  # noqa: F401  # importing the package registers every path pattern

from redpool.metrics import path_pattern


def test_instance_segments_become_id():
    assert (
        path_pattern("/redfish/v1/Systems/1/Processors/CPU.Socket.1")
        == "/redfish/v1/Systems/{id}/Processors/{id}"
    )


def test_query_string_and_fragment_are_not_part_of_the_label():
    assert (
        path_pattern("/redfish/v1/Systems/1?$select=Name") == "/redfish/v1/Systems/{id}"
    )
    assert (
        path_pattern("/redfish/v1/Chassis/1/Power#/Voltages/0")
        == "/redfish/v1/Chassis/{id}/Power"
    )


def test_two_instances_of_the_same_resource_share_one_label():
    first = path_pattern("/redfish/v1/Chassis/1/Drives/Disk.Bay.0")
    second = path_pattern("/redfish/v1/Chassis/1/Drives/Disk.Bay.7")

    assert first == second == "/redfish/v1/Chassis/{id}/Drives/{id}"


def test_dimm_and_processor_instances_share_a_label():
    assert path_pattern("/redfish/v1/Systems/1/Memory/DIMM.1") == path_pattern(
        "/redfish/v1/Systems/1/Memory/DIMM.24"
    )


def test_service_root_and_collections_keep_their_names():
    assert path_pattern("/redfish/v1") == "/redfish/v1"
    assert path_pattern("/redfish/v1/Systems") == "/redfish/v1/Systems"
    assert (
        path_pattern("/redfish/v1/UpdateService/FirmwareInventory/BIOS")
        == "/redfish/v1/UpdateService/FirmwareInventory/{id}"
    )


def test_a_collection_the_registry_does_not_know_degrades_to_id():
    """Unknown segments are replaced rather than kept, so the label cannot grow."""
    assert path_pattern("/redfish/v1/Fake/1") == "/redfish/v1/{id}/{id}"
