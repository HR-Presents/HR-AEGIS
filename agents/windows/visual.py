"""Local, foreground-bound visual observation."""

import ctypes
import time
from uuid import uuid4

import win32gui
from PIL import ImageGrab

from agents.windows.universal import (
    identify_window,
    same_window,
)


class VisualObserver:
    def __init__(self, identity):
        self.identity = identity

    def guard(self):
        if ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000:
            raise RuntimeError("Observation cancelled")

        current = identify_window(self.identity["hwnd"])

        if not same_window(self.identity, current):
            raise RuntimeError("Window identity changed")

        if current["minimized"]:
            raise RuntimeError("Window minimized")

        if not current["foreground"]:
            raise RuntimeError("Target is not foreground")

        return current

    def capture(self):
        current = self.guard()
        hwnd = current["hwnd"]

        rect = win32gui.GetWindowRect(hwnd)
        left, top, right, bottom = rect

        if right <= left or bottom <= top:
            raise RuntimeError("Invalid window dimensions")

        if (right-left) * (bottom-top) > 16000000:
            raise RuntimeError("Capture dimensions exceed limit")

        image = ImageGrab.grab(
            bbox=rect,
            all_screens=True,
        )

        try:
            self.guard()

            if win32gui.GetWindowRect(hwnd) != rect:
                raise RuntimeError("Window moved during capture")

            grayscale = image.convert("L")
            extrema = grayscale.getextrema()
            grayscale.close()

            if extrema[0] == extrema[1]:
                raise RuntimeError("Blank visual observation")

            return {
                "snapshot_id": uuid4().hex,
                "window": current,
                "bounds": list(rect),
                "width": image.width,
                "height": image.height,
                "observed_at": time.time(),
                "image": image,
            }

        except Exception:
            image.close()
            raise
