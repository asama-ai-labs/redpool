# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""HPE-specific ComputerSystem normalizer.

Promotes Oem.Hpe.Links.PCIDevices to top-level PCIeDevices (as a Links-style
array) so collectors can discover PCI devices via the standard Redfish path.
The OEM link is left in place.

Also registers a system response expander: expands PCIeDevices from the system's Chassis PCIeDevices
and enriches PCIeFunctions from each device's collection.
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs

from redpool.redfish_client import redfish_get_json

from ..._shared.system_chassis import chassis_from_system_body
from ...optional import OMIT, optional
from ...system_expanders import register_system_response_expander
from ...types import NormalizationContext
from ...url_rewrites import rewrite_odata_id
from ..pci_devices.hpe import hpe_member_ids, hpe_pcidevice_groups
from .base import BaseComputerSystemNormalizer


class _UnreportedLinks(list):
    """Keep the field map's [] default distinct from an explicit native array."""


def _hpe_pcie_devices(system: dict[str, Any]) -> Dict[str, Any] | List[Any]:
    """Return PCIeDevices link, promoting HPE OEM PCIDevices when present."""
    standard = system.get("PCIeDevices")
    if isinstance(standard, dict) and standard.get("@odata.id"):
        return standard
    if isinstance(standard, list):
        return standard

    hpe_links = (system.get("Oem") or {}).get("Hpe", {}).get("Links", {})
    pci_devices = hpe_links.get("PCIDevices")
    if isinstance(pci_devices, list) and pci_devices:
        first = pci_devices[0]
        if isinstance(first, dict) and first.get("@odata.id"):
            return [{"@odata.id": rewrite_odata_id(first["@odata.id"])}]
    if isinstance(pci_devices, dict) and pci_devices.get("@odata.id"):
        return [{"@odata.id": rewrite_odata_id(pci_devices["@odata.id"])}]

    return _UnreportedLinks()


def _hpe_system_oem(ctx: NormalizationContext) -> Dict[str, Any]:
    """Return Oem unchanged, plus Oem.Redpool copies of a few HPE labels.

    PCAPartNumber, PostState, and AggregateHealthStatus fields are copied into
    Oem.Redpool for generic collector labels. Oem.Hpe is not rewritten.
    """
    oem = ctx.data.get("Oem") or {}
    oem = copy.deepcopy(oem) if isinstance(oem, dict) else {}

    rp: Dict[str, Any] = (
        dict(oem.get("Redpool") or {}) if isinstance(oem.get("Redpool"), dict) else {}
    )
    hpe = oem.get("Hpe") if isinstance(oem.get("Hpe"), dict) else {}
    pca = hpe.get("PCAPartNumber")
    if isinstance(pca, str) and pca.strip():
        rp["PCAPartNumber"] = pca.strip()
    post = hpe.get("PostState")
    if isinstance(post, str) and post.strip():
        rp["PostState"] = post.strip()
    agg = hpe.get("AggregateHealthStatus")
    if isinstance(agg, dict):
        fr = agg.get("FanRedundancy")
        if isinstance(fr, str) and fr.strip():
            rp["FanRedundancy"] = fr.strip()
        ash = agg.get("AggregateServerHealth")
        if isinstance(ash, str) and ash.strip():
            rp["AggregateServerHealth"] = ash.strip()
    if rp:
        oem["Redpool"] = rp
    return oem


def _hpe_memory_summary(ctx: NormalizationContext) -> Dict[str, Any]:
    """MemorySummary with Status.Health from HealthRollup or the HPE aggregate memory health.

    HPE reports memory health as HealthRollup or as Oem.Hpe.AggregateHealthStatus.Memory.
    No capture gives a memory-specific State, so State is passed through only if the BMC sent it.
    """
    summary = ctx.data.get("MemorySummary")
    if not isinstance(summary, dict):
        return {}
    out = copy.deepcopy(summary)
    status = out.get("Status")
    status = dict(status) if isinstance(status, dict) else {}
    if not status.get("Health"):
        agg = ((ctx.data.get("Oem") or {}).get("Hpe") or {}).get(
            "AggregateHealthStatus"
        )
        memory = agg.get("Memory") if isinstance(agg, dict) else None
        mem_status = memory.get("Status") if isinstance(memory, dict) else None
        health = (
            (mem_status or {}).get("Health") if isinstance(mem_status, dict) else None
        )
        health = health or status.get("HealthRollup")
        if health:
            status["Health"] = health
    if status:
        out["Status"] = status
    return out


class HPEComputerSystemNormalizer(BaseComputerSystemNormalizer):
    """ComputerSystem normalizer for HPE; promotes PCIDevices from Oem to top-level."""

    def field_map(self) -> Dict[str, Any]:
        base = super().field_map()
        return {
            **base,
            "PCIeDevices": lambda ctx: _hpe_pcie_devices(ctx.data),
            "PCIeDevices@odata.count": optional("PCIeDevices@odata.count"),
            "PCIeFunctions": lambda ctx: ctx.data.get(
                "PCIeFunctions", _UnreportedLinks()
            ),
            "PCIeFunctions@odata.count": optional("PCIeFunctions@odata.count"),
            "HostWatchdogTimer": lambda _ctx: OMIT,
            "MemorySummary": _hpe_memory_summary,
            "Oem": _hpe_system_oem,
        }


# -----------------------------------------------------------------------------
# System response expander: PCIeDevices from Chassis + PCIeFunctions enrichment
# -----------------------------------------------------------------------------


def _oem_pcie_links(
    client: Any, path: str, want_functions: bool
) -> tuple[list[dict[str, str]], list[dict[str, str]] | None]:
    """Match the rewrite's one-based function URIs in FunctionNumber order."""
    oem = f"{path}/PCIDevices"
    collection = redfish_get_json(client, oem)
    groups, complete = hpe_pcidevice_groups(client, oem, collection=collection)
    ids = sorted(groups, key=lambda i: (int(i) if i.isdigit() else 999, i))
    if not ids:
        ids, _ = hpe_member_ids(collection, oem)
    public = f"{path}/PCIeDevices"
    devices = [{"@odata.id": f"{public}/{i}"} for i in ids]
    if not want_functions or not complete:
        return devices, None
    return devices, [
        {"@odata.id": f"{public}/{i}/PCIeFunctions/{n}"}
        for i in ids
        for n in range(1, len(groups[i]) + 1)
    ]


def _expand_hpe_system_pcie_devices(
    system: dict[str, Any], path: str, client: Any, want_functions: bool
) -> tuple[Any, list[dict[str, str]] | None]:
    """Return public device links and, only for complete membership, functions."""
    devices = _hpe_pcie_devices(system)
    public = f"{path}/PCIeDevices"
    if not isinstance(devices, list) or not devices:
        return devices, None

    # A promoted OEM collection is served by the chassis rewrite when possible.
    # Keep its source until we have read the matching function collections.
    if devices == [{"@odata.id": public}]:
        chassis = chassis_from_system_body(system) or "/redfish/v1/Chassis/1"
        source = f"{chassis}/PCIeDevices"
        ids, complete = hpe_member_ids(redfish_get_json(client, source), source)
        if not ids:
            # iLO can return a chassis collection with only blank @odata.id.
            links, functions = _oem_pcie_links(client, path, want_functions)
            return links or devices, functions
        devices = [{"@odata.id": f"{public}/{i}"} for i in ids]
    else:
        # A native list already points at the backend's device resources.
        source = public
        ids, complete = hpe_member_ids({"Members": devices}, source)
        complete = complete and len(ids) == system.get(
            "PCIeDevices@odata.count", len(ids)
        )

    if not want_functions or not complete:
        return devices, None
    functions = []
    for i in ids:
        uri = f"{source}/{i}/PCIeFunctions"
        try:
            members, complete = hpe_member_ids(redfish_get_json(client, uri), uri)
        except Exception:
            return devices, None
        if not complete:
            return devices, None
        functions.extend(
            {"@odata.id": f"{public}/{i}/PCIeFunctions/{n}"} for n in members
        )
    return devices, functions


def expand_system_response_hpe(
    data: Dict[str, Any],
    path: str,
    client: Any,
    *,
    proxy_request: Optional[Any] = None,
    backend_client: Optional[Any] = None,
    server_metadata: Optional[Any] = None,
) -> Dict[str, Any]:
    """Expand HPE PCIe links while respecting the proxy's prior projection."""
    path, _, query = path.partition("?")
    path = path.rstrip("/")
    if not path.startswith("/redfish/v1/Systems/") or path.count("/") != 4:
        return data
    selected = {
        key.split("/", 1)[0].strip()
        for value in parse_qs(query).get("$select", [])
        for key in value.split(",")
        if key.strip()
    }
    fields = {"PCIeFunctions", "PCIeFunctions@odata.count"}
    if selected and selected.isdisjoint(fields | {"PCIeDevices"}):
        if "*" not in selected or "PCIeDevices" not in data:
            return data
    all_fields = not selected or "*" in selected
    want_devices = all_fields or "PCIeDevices" in selected
    want_functions = all_fields or not selected.isdisjoint(fields)

    out = data.copy()
    system = {k: v for k, v in data.items() if not isinstance(v, _UnreportedLinks)}
    # Function-only selects lose the device list. Other projections can hide
    # native function membership or Links.Chassis. Recover only missing inputs.
    if (
        selected
        and proxy_request is not None
        and (
            (want_devices and "PCIeDevices" not in system)
            or (want_functions and fields.isdisjoint(system))
        )
    ):
        full = redfish_get_json(client, path)
        if not full or (
            "PCIeDevices" in system and system["PCIeDevices"] != _hpe_pcie_devices(full)
        ):
            return data
        # A projected Links object can omit Chassis. Discover from the full
        # system while keeping the caller's projection in out.
        system = full

    if not fields.isdisjoint(system):
        for key in fields:
            if key in system and (all_fields or key in selected):
                out[key] = system[key]
        want_functions = False
    if want_devices or want_functions:
        devices, functions = _expand_hpe_system_pcie_devices(
            system, path, client, want_functions
        )
        if want_devices:
            out["PCIeDevices"] = devices
        if functions is not None:
            if all_fields or "PCIeFunctions" in selected:
                out["PCIeFunctions"] = functions
            if all_fields or "PCIeFunctions@odata.count" in selected:
                out["PCIeFunctions@odata.count"] = len(functions)
    return out


# Register so the proxy can look up by vendor
register_system_response_expander("HPE", expand_system_response_hpe)
