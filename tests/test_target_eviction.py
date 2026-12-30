# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Per-BMC state is bounded: the least recently used targets are dropped."""

import threading
import unittest
from unittest import mock

from redpool.proxy import RedfishProxy


def _url(i: int) -> str:
    return f"https://bmc{i}.example"


class TestTargetEviction(unittest.TestCase):
    def test_state_stays_under_the_cap(self) -> None:
        proxy = RedfishProxy(max_targets=10)
        for i in range(500):
            with proxy._bmc_io_lock(_url(i)):
                pass

        self.assertLessEqual(len(proxy._bmc_io_locks), 10)
        self.assertLessEqual(len(proxy._target_last_used), 10)

    def test_least_recently_used_goes_first(self) -> None:
        proxy = RedfishProxy(max_targets=10)

        with mock.patch(
            "redpool.proxy.time.monotonic", side_effect=iter(range(10_000))
        ):
            for i in range(10):
                with proxy._bmc_io_lock(_url(i)):
                    pass

            with proxy._bmc_io_lock(_url(0)):
                pass  # refresh the oldest

            with proxy._bmc_io_lock(_url(10)):
                pass  # now over the cap

        self.assertIn(_url(0), proxy._bmc_io_locks)
        self.assertNotIn(_url(1), proxy._bmc_io_locks)
        self.assertIn(_url(10), proxy._bmc_io_locks)

    def test_a_target_in_flight_is_never_evicted(self) -> None:
        proxy = RedfishProxy(max_targets=5)
        acquired = threading.Event()
        release = threading.Event()

        def hold() -> None:
            with proxy._bmc_io_lock(_url(0)):
                acquired.set()
                release.wait(5)

        t = threading.Thread(target=hold)
        t.start()
        self.assertTrue(acquired.wait(5))

        try:
            for i in range(1, 50):
                with proxy._bmc_io_lock(_url(i)):
                    pass

            self.assertIn(_url(0), proxy._bmc_io_locks)
        finally:
            release.set()
            t.join(5)

        self.assertFalse(t.is_alive())

    def test_a_waiting_request_lock_is_not_evicted(self) -> None:
        proxy = RedfishProxy(max_targets=1)

        holder_entered = threading.Event()
        release_holder = threading.Event()
        waiter_started = threading.Event()
        waiter_entered = threading.Event()
        release_waiter = threading.Event()

        def holder() -> None:
            with proxy._bmc_io_lock(_url(0)):
                holder_entered.set()
                release_holder.wait(5)

        def waiter() -> None:
            waiter_started.set()
            with proxy._bmc_io_lock(_url(0)):
                waiter_entered.set()
                release_waiter.wait(5)

        holder_thread = threading.Thread(target=holder)
        waiter_thread = threading.Thread(target=waiter)

        holder_thread.start()

        try:
            self.assertTrue(holder_entered.wait(5))

            waiter_thread.start()
            self.assertTrue(waiter_started.wait(5))

            # Wait until the waiter has reserved the lock before triggering eviction.
            for _ in range(5000):
                with proxy._bmc_io_locks_guard:
                    reservations = proxy._bmc_io_lock_reservations.get(_url(0), 0)

                if reservations >= 2:
                    break

                threading.Event().wait(0.001)

            self.assertGreaterEqual(reservations, 2)

            # Requesting another BMC creates eviction pressure.
            with proxy._bmc_io_lock(_url(1)):
                pass

            self.assertIn(_url(0), proxy._bmc_io_locks)

            # The waiter must remain blocked while the holder owns the lock.
            self.assertFalse(waiter_entered.wait(0.1))

            release_holder.set()
            self.assertTrue(waiter_entered.wait(5))

        finally:
            release_holder.set()
            release_waiter.set()
            holder_thread.join(5)

            if waiter_thread.ident is not None:
                waiter_thread.join(5)

        self.assertFalse(holder_thread.is_alive())
        self.assertFalse(waiter_thread.is_alive())

    def test_clients_are_closed_and_the_gauge_drops(self) -> None:
        proxy = RedfishProxy(max_targets=3)
        clients = {}

        for i in range(3):
            url = _url(i)

            with proxy._bmc_io_lock(url):
                pass

            clients[url] = (mock.Mock(), mock.Mock())
            proxy.redfish_clients[(url, "anon")] = clients[url][0]
            proxy.redfish_clients[(url, "auth")] = clients[url][1]

        with mock.patch("redpool.proxy.metrics.ACTIVE_BMC_CONNECTIONS") as gauge:
            for i in range(3, 6):
                with proxy._bmc_io_lock(_url(i)):
                    pass

        evicted = [u for u in clients if u not in proxy._bmc_io_locks]
        self.assertTrue(evicted)

        for url in evicted:
            self.assertNotIn((url, "anon"), proxy.redfish_clients)
            self.assertNotIn((url, "auth"), proxy.redfish_clients)
            clients[url][0].close.assert_called_once()
            clients[url][1].close.assert_called_once()

        self.assertEqual(gauge.dec.call_count, 2 * len(evicted))

    def test_reservation_is_not_created_when_eviction_fails(self) -> None:
        proxy = RedfishProxy(max_targets=1)
        url = _url(0)

        with mock.patch.object(
            proxy,
            "_evict_idle_targets",
            side_effect=RuntimeError("Eviction failed"),
        ):
            with self.assertRaisesRegex(RuntimeError, "Eviction failed"):
                with proxy._bmc_io_lock(url):
                    pass

        self.assertNotIn(url, proxy._bmc_io_lock_reservations)

    def test_reservation_is_released_when_evicted_client_close_fails(self) -> None:
        proxy = RedfishProxy(max_targets=1)
        old_url = _url(0)
        new_url = _url(1)

        with proxy._bmc_io_lock(old_url):
            pass

        client = mock.Mock()
        client.close.side_effect = RuntimeError("Close failed")
        proxy.redfish_clients[(old_url, "anon")] = client

        with self.assertRaisesRegex(RuntimeError, "Close failed"):
            with proxy._bmc_io_lock(new_url):
                pass

        self.assertNotIn(new_url, proxy._bmc_io_lock_reservations)

    def test_reservation_is_released_when_lock_acquisition_fails(self) -> None:
        proxy = RedfishProxy()
        url = _url(0)

        lock = mock.Mock()
        lock.acquire.side_effect = RuntimeError("Acquisition failed")
        proxy._bmc_io_locks[url] = lock

        with self.assertRaisesRegex(RuntimeError, "Acquisition failed"):
            with proxy._bmc_io_lock(url):
                pass

        self.assertNotIn(url, proxy._bmc_io_lock_reservations)


if __name__ == "__main__":
    unittest.main()
