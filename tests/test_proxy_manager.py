"""Tests for the proxy manager: rotation on block, exponential backoff, resets.

Issue 12g: assert that the proxy manager rotates on block, that benched
proxies back off exponentially, and that a successful request resets the
failure count. Time is driven by a fake clock so no test sleeps.
"""

import core.proxy_manager as proxy_manager_module
from core.proxy_manager import ProxyManager

PROXY_A = "http://proxy-a:8080"
PROXY_B = "http://proxy-b:8080"
PROXY_C = "http://proxy-c:8080"


class FakeClock:
    """Deterministic replacement for time.time()."""

    def __init__(self, start=1_000_000.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def use_clock(monkeypatch, clock):
    """Point ProxyManager at a fake clock for the current test."""
    monkeypatch.setattr(proxy_manager_module.time, "time", clock)
    return clock


# ---------------------------------------------------------------- no proxies


def test_get_returns_none_when_no_proxies_configured():
    manager = ProxyManager([])
    assert manager.get() is None


# ---------------------------------------------------------------- rotation


def test_get_returns_a_configured_proxy():
    manager = ProxyManager([PROXY_A, PROXY_B, PROXY_C])
    assert manager.get() in (PROXY_A, PROXY_B, PROXY_C)


def test_benched_proxy_is_not_served_again(monkeypatch):
    manager = ProxyManager([PROXY_A, PROXY_B])
    clock = use_clock(monkeypatch, FakeClock())

    manager.mark_failed(PROXY_A)

    # Only PROXY_B is available, so every pick must rotate to it.
    assert all(manager.get() == PROXY_B for _ in range(25))


def test_all_proxies_benched_falls_back_to_direct(monkeypatch):
    manager = ProxyManager([PROXY_A, PROXY_B])
    use_clock(monkeypatch, FakeClock())

    manager.mark_failed(PROXY_A)
    manager.mark_failed(PROXY_B)

    assert manager.get() is None


def test_failed_none_is_ignored(monkeypatch):
    manager = ProxyManager([PROXY_A])
    use_clock(monkeypatch, FakeClock())

    manager.mark_failed(None)  # direct-connection result must not crash

    assert manager.get() == PROXY_A


# ---------------------------------------------------------------- backoff


def test_first_failure_benches_for_five_minutes(monkeypatch):
    manager = ProxyManager([PROXY_A])
    clock = use_clock(monkeypatch, FakeClock())

    manager.mark_failed(PROXY_A)

    assert manager.banned_proxies[PROXY_A] == clock.now + 300

    clock.advance(299)
    assert manager.get() is None  # still benched

    clock.advance(1)  # bench expired exactly at 300s
    assert manager.get() == PROXY_A


def test_repeated_failures_back_off_exponentially(monkeypatch):
    manager = ProxyManager([PROXY_A])
    clock = use_clock(monkeypatch, FakeClock())

    manager.mark_failed(PROXY_A)  # 1st failure -> 5m
    assert manager.banned_proxies[PROXY_A] == clock.now + 300

    manager.mark_failed(PROXY_A)  # 2nd failure -> 15m
    assert manager.banned_proxies[PROXY_A] == clock.now + 900

    manager.mark_failed(PROXY_A)  # 3rd failure -> 45m
    assert manager.banned_proxies[PROXY_A] == clock.now + 2700

    clock.advance(2700)
    assert manager.get() == PROXY_A


def test_backoff_is_capped_at_forty_five_minutes(monkeypatch):
    manager = ProxyManager([PROXY_A])
    clock = use_clock(monkeypatch, FakeClock())

    for _ in range(4):
        manager.mark_failed(PROXY_A)

    assert manager.banned_proxies[PROXY_A] == clock.now + 2700


def test_recovered_proxy_is_served_again(monkeypatch):
    manager = ProxyManager([PROXY_A, PROXY_B])
    clock = use_clock(monkeypatch, FakeClock())

    manager.mark_failed(PROXY_A)
    clock.advance(300)  # PROXY_A bench expired

    served = {manager.get() for _ in range(50)}
    assert served == {PROXY_A, PROXY_B}


# ---------------------------------------------------------------- reset on success


def test_mark_ok_resets_the_bench(monkeypatch):
    manager = ProxyManager([PROXY_A])
    use_clock(monkeypatch, FakeClock())

    manager.mark_failed(PROXY_A)
    manager.mark_ok(PROXY_A)

    assert manager.get() == PROXY_A


def test_mark_ok_resets_the_failure_count(monkeypatch):
    manager = ProxyManager([PROXY_A])
    clock = use_clock(monkeypatch, FakeClock())

    manager.mark_failed(PROXY_A)
    manager.mark_failed(PROXY_A)  # two failures -> 15m bench
    manager.mark_ok(PROXY_A)  # success resets the failure count

    assert manager.failure_counts == {}

    manager.mark_failed(PROXY_A)  # fresh failure -> 5m again, not 45m
    assert manager.banned_proxies[PROXY_A] == clock.now + 300


def test_mark_ok_none_is_ignored(monkeypatch):
    manager = ProxyManager([PROXY_A])
    use_clock(monkeypatch, FakeClock())

    manager.mark_ok(None)
    manager.mark_ok("http://not-in-pool:8080")

    assert manager.get() == PROXY_A


# ---------------------------------------------------------------- stickiness


def test_same_flow_key_reuses_one_proxy(monkeypatch):
    manager = ProxyManager([PROXY_A, PROXY_B, PROXY_C])
    use_clock(monkeypatch, FakeClock())

    served = {manager.get(key="flow-1") for _ in range(25)}

    assert len(served) == 1
    assert served.pop() in (PROXY_A, PROXY_B, PROXY_C)


def test_flow_rotates_only_when_its_proxy_is_benched(monkeypatch):
    manager = ProxyManager([PROXY_A, PROXY_B, PROXY_C])
    use_clock(monkeypatch, FakeClock())

    first = manager.get(key="flow-1")
    assert all(manager.get(key="flow-1") == first for _ in range(10))

    manager.mark_failed(first)  # block detected -> rotate the flow
    rotated = manager.get(key="flow-1")

    assert rotated != first
    assert all(manager.get(key="flow-1") == rotated for _ in range(10))
