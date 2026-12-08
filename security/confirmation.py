"""Process-local confirmation for sensitive operations."""

import threading
import time


class ConfirmationGate:

    def __init__(self, ttl=60, clock=time.monotonic):
        self.ttl = ttl
        self.clock = clock
        self.lock = threading.Lock()
        self.pending = None

    def request(self, action):
        with self.lock:
            self.pending = (
                action,
                self.clock() + self.ttl,
            )

    def consume(self, action):
        with self.lock:
            pending = self.pending
            self.pending = None

            return bool(
                pending
                and pending[0] == action
                and self.clock() < pending[1]
            )

    def cancel(self):
        with self.lock:
            self.pending = None
