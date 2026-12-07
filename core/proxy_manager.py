import random
import time


class ProxyManager:
    """Rotates proxies with sticky flows, exponential backoff, and health resets.

    A failed proxy is benched with an exponential backoff (5m -> 15m -> 45m,
    capped at 45m) so a proxy that keeps failing stays benched longer than one
    that failed once. A successful request resets the failure count.
    """

    BASE_BENCH_SECONDS = 300  # 5 minutes
    BACKOFF_FACTOR = 3
    MAX_BENCH_SECONDS = 2700  # 45 minutes

    def __init__(self, proxy_list: list = None):
        self.proxies = proxy_list or []
        self.banned_proxies = {}
        self.failure_counts = {}
        self._sticky = {}

    def get(self, key: str = None) -> str:
        if not self.proxies:
            return None

        now = time.time()

        self.banned_proxies = {p: t for p, t in self.banned_proxies.items() if t > now}

        available = [p for p in self.proxies if p not in self.banned_proxies]

        if not available:
            print("[!] All proxies are currently benched. Using DIRECT connection.")
            return None

        if key is not None:
            sticky_proxy = self._sticky.get(key)
            if sticky_proxy in available:
                return sticky_proxy

        proxy = random.choice(available)

        if key is not None:
            self._sticky[key] = proxy

        return proxy

    def _bench_seconds(self, proxy_url: str) -> float:
        failures = self.failure_counts.get(proxy_url, 0) + 1
        self.failure_counts[proxy_url] = failures
        bench = self.BASE_BENCH_SECONDS * (self.BACKOFF_FACTOR ** (failures - 1))
        return min(bench, self.MAX_BENCH_SECONDS)

    def mark_failed(self, proxy_url: str):
        if proxy_url:
            bench = self._bench_seconds(proxy_url)
            self.banned_proxies[proxy_url] = time.time() + bench
            print(f"  [-] Benched proxy for {int(bench // 60)} mins: {proxy_url}")

    def mark_ok(self, proxy_url: str):
        if proxy_url:
            self.failure_counts.pop(proxy_url, None)
            self.banned_proxies.pop(proxy_url, None)
