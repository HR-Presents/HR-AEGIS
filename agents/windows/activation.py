"""Controlled activation of identified application windows."""

import time

import win32gui
import win32con

from agents.windows.native import check_cancel
from agents.windows.universal import (
    identify_window,
    same_window,
)


def activate_window(identity, timeout=8):
    hwnd = identity["hwnd"]
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        check_cancel()

        current = identify_window(hwnd)

        if not same_window(identity, current):
            raise RuntimeError("Window identity changed")

        if current["foreground"] and not current["minimized"]:
            return current

        try:
            if current["minimized"]:
                win32gui.ShowWindow(
                    hwnd, win32con.SW_RESTORE
                )

            win32gui.SetForegroundWindow(hwnd)

        except Exception:
            pass

        time.sleep(0.3)

    raise RuntimeError(
        "Windows did not permit foreground activation"
    )
