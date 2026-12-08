
"""Small, thread-safe, expiring research retrieval cache."""

import time
import threading

from collections import OrderedDict


class EvidenceCache:

    def __init__(self, capacity=32, ttl=300):
        self.capacity = capacity
        self.ttl = ttl
        self.entries = OrderedDict()
        self.lock = threading.Lock()

    def get(self, key):
        with self.lock:
            entry = self.entries.get(key)

            if entry is None:
                return None

            created, value = entry

            if time.monotonic() - created >= self.ttl:
                del self.entries[key]
                return None

            self.entries.move_to_end(key)
            return dict(value)

    def put(self, key, value):
        with self.lock:
            self.entries[key] = (
                time.monotonic(), dict(value)
            )

            self.entries.move_to_end(key)

            while len(self.entries) > self.capacity:
                self.entries.popitem(last=False)

    def clear(self):
        with self.lock:
            self.entries.clear()


CACHE = EvidenceCache()
