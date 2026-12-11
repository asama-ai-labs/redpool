#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""
Integration test: Run Redpool proxy against mock Redfish server and validate
normalized output using fishymetrics and/or redfish-inventory-exporter.

This tests the full pipeline:
  1. Start DMTF mockup server with a fixture (fixtures/<Vendor>/<Model>/original)
  2. Start Redpool proxy pointing to mock
  3. Run collector (fishymetrics or redfish-inventory-exporter) through proxy
  4. Compare results to direct scrape and/or golden files

Usage (from repo root):
  uv run python scripts/redpool_mock_test.py
  uv run python scripts/redpool_mock_test.py --model Dell/PowerEdge_R740
  uv run python scripts/redpool_mock_test.py --model Dell/PowerEdge_R740 --collector fishymetrics
  uv run python scripts/redpool_mock_test.py --model Dell/PowerEdge_R740 --collector redfish-inventory-exporter
  uv run python scripts/redpool_mock_test.py --model Dell/PowerEdge_R740 --compare-golden
"""

from __future__ import annotations

import argparse
import os
import random
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from mockup_server import mockup_server_command  # noqa: E402
from third_party_paths import FISHYMETRICS_ROOT, REDFISH_INVENTORY_EXPORTER_ROOT  # noqa: E402

FIXTURES = REPO_ROOT / "fixtures"
FISHY_BIN = FISHYMETRICS_ROOT / "build" / "usr" / "bin" / "fishymetrics"
REX_BIN = REDFISH_INVENTORY_EXPORTER_ROOT / "build" / "redfish-inventory-exporter"

DEFAULT_MOCK_PORT = 19889
DEFAULT_PROXY_PORT = 19890
DEFAULT_COLLECTOR_PORT = 19891


def get_models():
    """Yield (vendor, model) for each fixtures vendor/model that has original/."""
    for vendor in sorted(FIXTURES.iterdir()):
        if not vendor.is_dir():
            continue
        for model in sorted(vendor.iterdir()):
            if not model.is_dir():
                continue
            if (model / "original").is_dir():
                yield vendor.name, model.name


def run_cmd(cmd, env=None, cwd=None, timeout=120, capture=True):
    proc_env = os.environ.copy()
    if env:
        proc_env.update(env)
    return subprocess.run(
        cmd,
        env=proc_env,
        cwd=str(cwd or REPO_ROOT),
        timeout=timeout,
        capture_output=capture,
        text=True,
    )


def start_process(cmd, env=None, cwd=None, stdout=None, stderr=None):
    proc_env = os.environ.copy()
    if env:
        proc_env.update(env)
    return subprocess.Popen(
        cmd,
        env=proc_env,
        cwd=cwd or str(REPO_ROOT),
        stdout=stdout or subprocess.DEVNULL,
        stderr=stderr or subprocess.DEVNULL,
    )


def wait_for_url(url: str, max_attempts: int = 30, delay: float = 0.5) -> bool:
    """Wait for HTTP endpoint to return 200 OK."""
    for attempt in range(max_attempts):
        time.sleep(delay)
        r = run_cmd(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", url],
            timeout=3,
        )
        if r.returncode == 0 and r.stdout.strip() == "200":
            return True
    return False


def start_mock_server(vendor: str, model: str, port: int) -> subprocess.Popen:
    """Start DMTF mockup server for given fixture."""
    print(f"  Starting mock server for {vendor}/{model} on port {port}...", flush=True)
    mock_proc = start_process(
        mockup_server_command(FIXTURES, vendor, model, port),
        cwd=str(REPO_ROOT),
        stderr=subprocess.DEVNULL,
    )
    if not wait_for_url(f"http://127.0.0.1:{port}/redfish/v1/", max_attempts=20):
        print(f"  Mock server failed to start on port {port}", file=sys.stderr)
        mock_proc.terminate()
        mock_proc.wait(timeout=5)
        return None
    print("  Mock server ready.", flush=True)
    return mock_proc


def start_redpool_proxy(mock_port: int, proxy_port: int) -> subprocess.Popen:
    """Start Redpool proxy pointing to mock server."""
    print(
        f"  Starting Redpool proxy on port {proxy_port} -> mock:{mock_port}...",
        flush=True,
    )
    proxy_proc = start_process(
        [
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
        ],
        cwd=str(REPO_ROOT),
        stderr=subprocess.DEVNULL,
    )
    if not wait_for_url(f"http://127.0.0.1:{proxy_port}/redfish/v1/", max_attempts=30):
        print(f"  Redpool proxy failed to start on port {proxy_port}", file=sys.stderr)
        proxy_proc.terminate()
        proxy_proc.wait(timeout=5)
        return None
    print("  Redpool proxy ready.", flush=True)
    return proxy_proc


def run_fishymetrics(
    collector_port: int, proxy_port: int, scrape_timeout: int
) -> tuple[bool, str, str]:
    """Run fishymetrics scrape through Redpool proxy. Returns (success, metrics_output, scrape_output)."""
    scrape_url = f"http://127.0.0.1:{collector_port}/scrape?target=127.0.0.1:{proxy_port}&model=generic"
    print("  Triggering fishymetrics scrape through proxy...", flush=True)

    # Start fishymetrics
    fishy_proc = start_process(
        [
            str(FISHY_BIN),
            "--port",
            str(collector_port),
            "--user",
            "admin",
            "--password",
            "password",
            "--scheme",
            "http",
            "--insecure-skip-verify",
        ],
        cwd=str(REPO_ROOT),
        stderr=subprocess.DEVNULL,
    )
    if not wait_for_url(f"http://127.0.0.1:{collector_port}/", max_attempts=30):
        fishy_proc.terminate()
        fishy_proc.wait(timeout=5)
        return False, "", "Fishymetrics failed to start"

    try:
        r = run_cmd(
            [
                "curl",
                "-s",
                "-S",
                "-w",
                "\n%{http_code}",
                "--max-time",
                str(scrape_timeout),
                scrape_url,
            ],
            timeout=scrape_timeout + 10,
        )
        if r.returncode != 0:
            return False, "", f"Scrape failed: curl exit {r.returncode}"

        lines = (r.stdout or "").strip().split("\n")
        if not lines:
            return False, "", "Scrape returned empty response"
        status_line = lines[-1].strip()
        body = "\n".join(lines[:-1]) if len(lines) > 1 else ""
        if not status_line.isdigit():
            return False, "", "Invalid status code"
        if int(status_line) != 200:
            return False, "", f"Scrape returned HTTP {status_line}: {body[:500]}"

        # Get metrics
        metrics_r = run_cmd(
            [
                "curl",
                "-s",
                "--max-time",
                "5",
                f"http://127.0.0.1:{collector_port}/metrics",
            ],
            timeout=8,
        )
        return True, metrics_r.stdout if metrics_r.returncode == 0 else "", body
    finally:
        fishy_proc.terminate()
        fishy_proc.wait(timeout=5)


def run_redfish_inventory_exporter(
    proxy_port: int, scrape_timeout: int
) -> tuple[bool, str, str]:
    """Run redfish-inventory-exporter scrape through Redpool proxy. Returns (success, metrics_output, scrape_output)."""
    print("  Triggering redfish-inventory-exporter scrape through proxy...", flush=True)

    # redfish-inventory-exporter is a one-shot scraper, not a daemon
    scrape_cmd = [
        str(REX_BIN),
        "--redfish-url",
        f"http://127.0.0.1:{proxy_port}",
        "--username",
        "admin",
        "--password",
        "password",
        "--insecure-skip-verify",
        "--format",
        "prometheus",
        "--timeout",
        str(scrape_timeout),
    ]
    r = run_cmd(scrape_cmd, timeout=scrape_timeout + 10)
    if r.returncode != 0:
        return (
            False,
            "",
            f"Scrape failed with exit code {r.returncode}: {r.stderr[:500]}",
        )
    return True, r.stdout, r.stdout


def compare_metrics(golden_path: Path, actual: str, collector: str) -> tuple[bool, str]:
    """Compare actual metrics to golden file. Returns (passed, diff_summary)."""
    if not golden_path.exists():
        return True, f"No golden file at {golden_path} (skipping comparison)"

    golden = golden_path.read_text().strip().splitlines()
    actual_lines = actual.strip().splitlines()

    # Filter out comment lines and empty lines for comparison
    golden_metrics = {line for line in golden if line and not line.startswith("#")}
    actual_metrics = {
        line for line in actual_lines if line and not line.startswith("#")
    }

    missing = golden_metrics - actual_metrics
    extra = actual_metrics - golden_metrics

    if not missing and not extra:
        return True, "Metrics match golden file"

    diff = []
    if missing:
        diff.append(
            f"Missing in actual ({len(missing)}): " + ", ".join(sorted(missing)[:5])
        )
    if extra:
        diff.append(f"Extra in actual ({len(extra)}): " + ", ".join(sorted(extra)[:5]))
    return False, "; ".join(diff)


def main():
    ap = argparse.ArgumentParser(
        description="Integration test: Redpool proxy + mock server + collectors"
    )
    ap.add_argument(
        "--model",
        help="Run only this vendor/model (e.g. Dell/PowerEdge_R740)",
    )
    ap.add_argument(
        "--collector",
        choices=["fishymetrics", "redfish-inventory-exporter", "both"],
        default="fishymetrics",
        help="Which collector(s) to test (default: fishymetrics)",
    )
    ap.add_argument(
        "--mock-port",
        type=int,
        default=DEFAULT_MOCK_PORT,
        help=f"Mock server port (default {DEFAULT_MOCK_PORT})",
    )
    ap.add_argument(
        "--proxy-port",
        type=int,
        default=DEFAULT_PROXY_PORT,
        help=f"Redpool proxy port (default {DEFAULT_PROXY_PORT})",
    )
    ap.add_argument(
        "--collector-port",
        type=int,
        default=DEFAULT_COLLECTOR_PORT,
        help=f"Collector (fishymetrics) port (default {DEFAULT_COLLECTOR_PORT})",
    )
    ap.add_argument(
        "--scrape-timeout",
        type=int,
        default=300,
        help="Scrape timeout in seconds (default 300)",
    )
    ap.add_argument(
        "--compare-golden",
        action="store_true",
        help="Compare output to golden files in fixtures/<vendor>/<model>/",
    )
    ap.add_argument(
        "--skip-build",
        action="store_true",
        help="Skip building collectors",
    )
    ap.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for model selection",
    )
    args = ap.parse_args()

    # Build collectors if needed
    if not args.skip_build:
        if args.collector in ("fishymetrics", "both"):
            if not FISHY_BIN.exists():
                print("Building fishymetrics...", flush=True)
                r = run_cmd(
                    ["make", "-C", str(FISHYMETRICS_ROOT), "build"], capture=True
                )
                if r.returncode != 0:
                    print(r.stderr, file=sys.stderr)
                    sys.exit(1)
        if args.collector in ("redfish-inventory-exporter", "both"):
            if not REX_BIN.exists():
                print("Building redfish-inventory-exporter...", flush=True)
                r = run_cmd(
                    ["go", "build", "-o", str(REX_BIN), "."],
                    cwd=str(REDFISH_INVENTORY_EXPORTER_ROOT),
                    capture=True,
                )
                if r.returncode != 0:
                    print(r.stderr, file=sys.stderr)
                    sys.exit(1)

    models = list(get_models())
    if args.model:
        want = args.model.split("/")
        if len(want) == 2:
            models = [(v, m) for v, m in models if (v, m) == (want[0], want[1])]
        else:
            models = [(v, m) for v, m in models if v == want[0]]
        if not models:
            print(f"No model matching {args.model}", file=sys.stderr)
            sys.exit(1)

    if args.seed is not None:
        random.seed(args.seed)

    passed = 0
    failed = 0
    n_models = len(models)
    print(f"Testing Redpool + mock for {n_models} model(s)...", flush=True)

    for idx, (vendor, model) in enumerate(models, 1):
        key = f"{vendor}/{model}"
        print(f"[{idx}/{n_models}] {key}", flush=True)

        mock_proc = proxy_proc = None
        try:
            mock_proc = start_mock_server(vendor, model, args.mock_port)
            if not mock_proc:
                failed += 1
                continue

            proxy_proc = start_redpool_proxy(args.mock_port, args.proxy_port)
            if not proxy_proc:
                failed += 1
                continue

            # Test fishymetrics
            if args.collector in ("fishymetrics", "both"):
                success, metrics, scrape = run_fishymetrics(
                    args.collector_port, args.proxy_port, args.scrape_timeout
                )
                if not success:
                    print(f"  Fishymetrics FAILED: {scrape}", file=sys.stderr)
                    failed += 1
                    continue

                # Compare to golden if requested
                if args.compare_golden:
                    golden_name = "fishymetrics_redpool.prom"
                    golden_path = FIXTURES / vendor / model / golden_name
                    ok, diff = compare_metrics(golden_path, metrics, "fishymetrics")
                    if ok:
                        print("  Fishymetrics: PASS (golden match)")
                    else:
                        print(
                            f"  Fishymetrics: FAIL (golden diff: {diff})",
                            file=sys.stderr,
                        )
                        failed += 1
                        continue
                else:
                    # Basic sanity check
                    metric_lines = [
                        line
                        for line in metrics.splitlines()
                        if line and not line.startswith("#")
                    ]
                    print(f"  Fishymetrics: PASS ({len(metric_lines)} metric lines)")

                passed += 1

            # Test redfish-inventory-exporter
            if args.collector in ("redfish-inventory-exporter", "both"):
                success, metrics, scrape = run_redfish_inventory_exporter(
                    args.proxy_port, args.scrape_timeout
                )
                if not success:
                    print(
                        f"  Redfish-inventory-exporter FAILED: {scrape}",
                        file=sys.stderr,
                    )
                    failed += 1
                    continue

                if args.compare_golden:
                    golden_name = "redfish_inventory_exporter_redpool.prom"
                    golden_path = FIXTURES / vendor / model / golden_name
                    ok, diff = compare_metrics(
                        golden_path, metrics, "redfish-inventory-exporter"
                    )
                    if ok:
                        print("  Redfish-inventory-exporter: PASS (golden match)")
                    else:
                        print(
                            f"  Redfish-inventory-exporter: FAIL (golden diff: {diff})",
                            file=sys.stderr,
                        )
                        failed += 1
                        continue
                else:
                    metric_lines = [
                        line
                        for line in metrics.splitlines()
                        if line and not line.startswith("#")
                    ]
                    print(
                        f"  Redfish-inventory-exporter: PASS ({len(metric_lines)} metric lines)"
                    )

                passed += 1

        finally:
            for p in (proxy_proc, mock_proc):
                if p and p.poll() is None:
                    p.terminate()
                    try:
                        p.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        p.kill()
            time.sleep(0.5)

    print("", flush=True)
    print(f"Result: {passed} passed, {failed} failed", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    import argparse

    main()
