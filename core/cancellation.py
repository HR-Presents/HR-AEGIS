
import threading
from contextvars import ContextVar
from contextlib import contextmanager


class TaskCancelled(RuntimeError):
    pass


_current = ContextVar("aegis_cancellation", default=None)


class CancellationToken:
    def __init__(self):
        self.event = threading.Event()

    def cancel(self):
        self.event.set()

    @property
    def cancelled(self):
        return self.event.is_set()

    def check(self):
        if self.cancelled:
            raise TaskCancelled("Task cancellation requested")


@contextmanager
def cancellation_scope(token):
    marker = _current.set(token)
    try:
        token.check()
        yield token
    finally:
        _current.reset(marker)


def checkpoint():
    token = _current.get()
    if token is not None:
        token.check()
