"""주문 조회 결과를 잠깐 담아 둔다."""
import time


class Cache:
    def __init__(self, conf, log):
        self.enabled = conf["cache"]["enabled"]
        self.ttl = conf["cache"]["ttl_seconds"]
        self.items = {}
        if not self.enabled:
            log.info("cache bypass: disabled by config (cache.enabled=false)")

    def get(self, key):
        if not self.enabled:
            return None
        hit = self.items.get(key)
        if hit and hit[0] > time.time():
            return hit[1]
        return None

    def put(self, key, value):
        if self.enabled:
            self.items[key] = (time.time() + self.ttl, value)
