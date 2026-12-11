# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""
Integration tests for Redpool proxy against DMTF mockup server.

These tests start a mock server with a fixture, run Redpool proxy against it,
and validate the normalized output using collectors.

Requires fixtures submodule to be checked out.
"""

import pytest
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "fixtures"
SCRIPTS = REPO_ROOT / "scripts"

# Skip if fixtures not available
pytestmark = pytest.mark.skipif(
    not FIXTURES.is_dir() or not any(FIXTURES.iterdir()),
    reason="fixtures submodule not checked out",
)


def pytest_configure(config):
    config.addinivalue_line("markers", "integration: marks tests as integration tests")


@pytest.fixture(scope="session")
def mockup_server_path():
    return REPO_ROOT / "third_party" / "Redfish-Mockup-Server"


@pytest.fixture(scope="session")
def mock_fixtures():
    """Return list of (vendor, model) tuples that have fixtures."""
    if not FIXTURES.is_dir():
        return []
    models = []
    for vendor in sorted(FIXTURES.iterdir()):
        if not vendor.is_dir():
            continue
        for model in sorted(vendor.iterdir()):
            if not model.is_dir():
                continue
            if (model / "original").is_dir():
                models.append((vendor.name, model.name))
    return models


def start_mock_server(vendor: str, model: str, port: int, mockup_server_dir: Path):
    """Start DMTF mockup server and return process."""
    import subprocess

    cmd = [
        "uv",
        "run",
        "--no-project",
        "--with-requirements",
        str(mockup_server_dir / "requirements.txt"),
        "python",
        str(mockup_server_dir / "redfishMockupServer.py"),
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--dir",
        str(FIXTURES / vendor / model / "original"),
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc


def wait_for_url(url: str, max_attempts: int = 30, delay: float = 0.5) -> bool:
    """Wait for HTTP endpoint to return 200 OK."""
    import subprocess

    for _ in range(max_attempts):
        time.sleep(delay)
        r = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", url],
            timeout=3,
            capture_output=True,
            text=True,
        )
        if r.returncode == 0 and r.stdout.strip() == "200":
            return True
    return False


def start_redpool_proxy(mock_port: int, proxy_port: int):
    """Start Redpool proxy pointing to mock server."""
    import subprocess

    cmd = [
        "uv",
        "run",
        "redpool-proxy",
        "-p",
        str(proxy_port),
        "--listen-host",
        "0.0.0.0",
        "--set",
        "proxy.tls_verify=false",
        "--set",
        "allowed_targets=127.0.0.1",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc


@pytest.mark.integration
@pytest.mark.parametrize("vendor,model", [("Dell", "PowerEdge_R740")])
def test_redpool_proxy_normalizes_dell_poweredge_r740(
    vendor, model, mock_fixtures, mockup_server_path
):
    """Test Redpool proxy normalizes Dell PowerEdge R740 fixture correctly."""
    import requests

    if (vendor, model) not in mock_fixtures:
        pytest.skip(f"Fixture {vendor}/{model} not available")

    mock_port = 19889
    proxy_port = 19890

    mock_proc = start_mock_server(vendor, model, mock_port, mockup_server_path)
    try:
        assert wait_for_url(f"http://127.0.0.1:{mock_port}/redfish/v1/"), (
            "Mock server didn't start"
        )

        proxy_proc = start_redpool_proxy(mock_port, proxy_port)
        try:
            assert wait_for_url(f"http://127.0.0.1:{proxy_port}/redfish/v1/"), (
                "Proxy didn't start"
            )

            # Test basic normalization via proxy
            headers = {
                "Accept": "application/json",
                "Authorization": "Basic YWRtaW46cGFzc3dvcmQ=",  # admin:password
            }

            # Get ServiceRoot
            r = requests.get(
                f"http://127.0.0.1:{proxy_port}/redfish/v1/",
                headers=headers,
                timeout=10,
            )
            assert r.status_code == 200
            data = r.json()
            assert "Systems" in data
            assert "Chassis" in data

            # Get Systems collection
            r = requests.get(
                f"http://127.0.0.1:{proxy_port}/redfish/v1/Systems",
                headers=headers,
                timeout=10,
            )
            assert r.status_code == 200
            systems = r.json()
            assert "Members" in systems
            assert len(systems["Members"]) > 0

            # Get a Processor
            proc_url = systems["Members"][0]["@odata.id"] + "/Processors"
            r = requests.get(
                f"http://127.0.0.1:{proxy_port}{proc_url}", headers=headers, timeout=10
            )
            assert r.status_code == 200
            processors = r.json()
            assert "Members" in processors
            assert len(processors["Members"]) > 0

            # Get first processor details
            proc_detail_url = processors["Members"][0]["@odata.id"]
            r = requests.get(
                f"http://127.0.0.1:{proxy_port}{proc_detail_url}",
                headers=headers,
                timeout=10,
            )
            assert r.status_code == 200
            proc = r.json()

            # Verify normalization: should have standard fields
            assert "@odata.type" in proc
            assert "Manufacturer" in proc
            assert "Model" in proc
            assert "ProcessorId" in proc
            assert "Status" in proc

            # Verify X-Redpool headers
            assert "X-Redpool-Status" in r.headers
            assert r.headers["X-Redpool-Status"] == "normalized"
            assert "X-Redpool-Vendor" in r.headers
            assert r.headers["X-Redpool-Vendor"] == "Dell"
            assert "X-Redpool-Model" in r.headers

        finally:
            proxy_proc.terminate()
            proxy_proc.wait(timeout=5)
    finally:
        mock_proc.terminate()
        mock_proc.wait(timeout=5)


@pytest.mark.integration
@pytest.mark.parametrize("vendor,model", [("Dell", "PowerEdge_R740")])
def test_redpool_proxy_comparison_direct_vs_proxy(
    vendor, model, mock_fixtures, mockup_server_path
):
    """Compare direct mock vs. Redpool proxy output for key resources."""
    import requests

    if (vendor, model) not in mock_fixtures:
        pytest.skip(f"Fixture {vendor}/{model} not available")

    mock_port = 19889
    proxy_port = 19890

    mock_proc = start_mock_server(vendor, model, mock_port, mockup_server_path)
    try:
        assert wait_for_url(f"http://127.0.0.1:{mock_port}/redfish/v1/"), (
            "Mock server didn't start"
        )

        proxy_proc = start_redpool_proxy(mock_port, proxy_port)
        try:
            assert wait_for_url(f"http://127.0.0.1:{proxy_port}/redfish/v1/"), (
                "Proxy didn't start"
            )

            headers = {
                "Accept": "application/json",
                "Authorization": "Basic YWRtaW46cGFzc3dvcmQ=",
            }

            # Get ServiceRoot from both
            r_direct = requests.get(
                f"http://127.0.0.1:{mock_port}/redfish/v1/", headers=headers, timeout=10
            )
            r_proxy = requests.get(
                f"http://127.0.0.1:{proxy_port}/redfish/v1/",
                headers=headers,
                timeout=10,
            )

            assert r_direct.status_code == 200
            assert r_proxy.status_code == 200

            direct = r_direct.json()
            proxy = r_proxy.json()

            # Proxy should have same structure but normalized
            assert "Systems" in direct
            assert "Systems" in proxy

            # Get Systems from both
            systems_direct = requests.get(
                f"http://127.0.0.1:{mock_port}{direct['Systems']['@odata.id']}",
                headers=headers,
                timeout=10,
            ).json()
            systems_proxy = requests.get(
                f"http://127.0.0.1:{proxy_port}{proxy['Systems']['@odata.id']}",
                headers=headers,
                timeout=10,
            ).json()

            # Both should have Members
            assert "Members" in systems_direct
            assert "Members" in systems_proxy

            # Get first System from both
            requests.get(
                f"http://127.0.0.1:{mock_port}{systems_direct['Members'][0]['@odata.id']}",
                headers=headers,
                timeout=10,
            ).json()
            sys_proxy = requests.get(
                f"http://127.0.0.1:{proxy_port}{systems_proxy['Members'][0]['@odata.id']}",
                headers=headers,
                timeout=10,
            ).json()

            # Proxy should have normalized fields
            assert "ProcessorSummary" in sys_proxy
            assert "MemorySummary" in sys_proxy
            assert "Status" in sys_proxy

            # Verify manufacturer is normalized
            assert sys_proxy.get("Manufacturer") == "Dell Inc."

        finally:
            proxy_proc.terminate()
            proxy_proc.wait(timeout=5)
    finally:
        mock_proc.terminate()
        mock_proc.wait(timeout=5)


@pytest.mark.integration
def test_redpool_metrics_endpoint(
    vendor="Dell", model="PowerEdge_R740", mock_fixtures=None, mockup_server_path=None
):
    """Test Redpool metrics endpoint is exposed and has expected metrics."""
    import requests

    if mock_fixtures is None or (vendor, model) not in mock_fixtures:
        pytest.skip(f"Fixture {vendor}/{model} not available")

    mock_port = 19889
    proxy_port = 19890
    metrics_port = 9201

    mock_proc = start_mock_server(vendor, model, mock_port, mockup_server_path)
    try:
        assert wait_for_url(f"http://127.0.0.1:{mock_port}/redfish/v1/"), (
            "Mock server didn't start"
        )

        proxy_proc = start_redpool_proxy(mock_port, proxy_port)
        try:
            assert wait_for_url(f"http://127.0.0.1:{proxy_port}/redfish/v1/"), (
                "Proxy didn't start"
            )

            # Make a request through proxy
            headers = {"Authorization": "Basic YWRtaW46cGFzc3dvcmQ="}
            requests.get(
                f"http://127.0.0.1:{proxy_port}/redfish/v1/",
                headers=headers,
                timeout=10,
            )

            # Check metrics endpoint
            r = requests.get(f"http://127.0.0.1:{metrics_port}/metrics", timeout=5)
            assert r.status_code == 200
            metrics = r.text

            # Check for key metrics
            assert "redpool_requests_total" in metrics
            assert "redpool_request_duration_seconds" in metrics
            assert 'vendor="Dell"' in metrics
            assert 'model="PowerEdge R740"' in metrics

        finally:
            proxy_proc.terminate()
            proxy_proc.wait(timeout=5)
    finally:
        mock_proc.terminate()
        mock_proc.wait(timeout=5)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
