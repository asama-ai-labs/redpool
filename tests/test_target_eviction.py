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
        # A request holds its BMC lock from its own thread; an RLock is re-entrant
        # for the thread that owns it, so the holder must be a different thread.
        proxy = RedfishProxy(max_targets=5)
        held = proxy._bmc_io_lock(_url(0))
        acquired, release = threading.Event(), threading.Event()

        def hold() -> None:
            with held:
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
            t.join()

    def test_a_fetched_but_not_yet_acquired_lock_is_not_evicted(self) -> None:
        proxy = RedfishProxy(max_targets=1)

        # Thread A reserves BMC 0's lock but does not acquire it yet.
        old_lease = proxy._bmc_io_lock(_url(0))

        a_ready = threading.Event()
        allow_a_to_acquire = threading.Event()
        c_entered = threading.Event()
        release_c = threading.Event()
        a_entered = threading.Event()
        overlap = threading.Event()

        # Store C's lock so the main test thread can verify lock identity.
        c_lock = []

        active_requests = 0
        active_lock = threading.Lock()

        def enter_critical_section() -> None:
            nonlocal active_requests
            with active_lock:
                active_requests += 1
                if active_requests > 1:
                    overlap.set()

        def leave_critical_section() -> None:
            nonlocal active_requests
            with active_lock:
                active_requests -= 1

        def thread_a() -> None:
            a_ready.set()

            if not allow_a_to_acquire.wait(5):
                return

            with old_lease:
                enter_critical_section()
                a_entered.set()
                leave_critical_section()

        def thread_c() -> None:
            new_lease = proxy._bmc_io_lock(_url(0))
            c_lock.append(new_lease._lock)

            with new_lease:
                enter_critical_section()
                c_entered.set()
                release_c.wait(5)
                leave_critical_section()

        thread_a_worker = threading.Thread(target=thread_a)
        thread_c_worker = threading.Thread(target=thread_c)

        thread_a_worker.start()

        try:
            self.assertTrue(a_ready.wait(5))

            # Thread B requests another BMC, triggering eviction pressure.
            with proxy._bmc_io_lock(_url(1)):
                pass

            # A's outstanding reservation must protect BMC 0.
            self.assertIn(_url(0), proxy._bmc_io_locks)

            # Thread C requests BMC 0 and must get the same underlying lock.
            thread_c_worker.start()
            self.assertTrue(c_entered.wait(5))

            # Explicitly verify that A and C received the same lock object.
            self.assertEqual(len(c_lock), 1)
            self.assertIs(old_lease._lock, c_lock[0])

            # Let A attempt to acquire its previously fetched lock.
            allow_a_to_acquire.set()

            # A must remain blocked while C holds the lock.
            self.assertFalse(a_entered.wait(0.1))

            # C releases the lock, allowing A to enter.
            release_c.set()
            self.assertTrue(a_entered.wait(5))

        finally:
            allow_a_to_acquire.set()
            release_c.set()

            thread_a_worker.join(5)

            if thread_c_worker.ident is not None:
                thread_c_worker.join(5)

        self.assertFalse(thread_a_worker.is_alive())
        self.assertFalse(thread_c_worker.is_alive())
        self.assertFalse(overlap.is_set())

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

    def test_reservation_is_released_when_eviction_fails(self) -> None:
        proxy = RedfishProxy(max_targets=1)

        with mock.patch.object(
            proxy,
            "_evict_idle_targets",
            side_effect=RuntimeError("Eviction failed"),
        ):
            with self.assertRaisesRegex(RuntimeError, "Eviction failed"):
                proxy._bmc_io_lock(_url(0))

        self.assertNotIn(_url(0), proxy._bmc_io_lock_reservations)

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
            proxy._bmc_io_lock(new_url)

        self.assertNotIn(new_url, proxy._bmc_io_lock_reservations)

    def test_reservation_is_released_when_lock_acquisition_fails(self) -> None:
        proxy = RedfishProxy()
        url = _url(0)

        lock = mock.Mock()
        lock.acquire.side_effect = RuntimeError("Acquisition failed")
        proxy._bmc_io_locks[url] = lock

        lease = proxy._bmc_io_lock(url)

        with self.assertRaisesRegex(RuntimeError, "Acquisition failed"):
            with lease:
                pass

        self.assertNotIn(url, proxy._bmc_io_lock_reservations)


if __name__ == "__main__":
    unittest.main()
