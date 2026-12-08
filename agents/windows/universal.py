"""Dynamic Windows observation and application identity."""

import ctypes
import time
from ctypes import wintypes
from uuid import uuid4

import psutil
import win32gui
import win32process
from pywinauto import Desktop


kernel = ctypes.WinDLL("kernel32", use_last_error=True)

kernel.OpenProcess.argtypes = [
    wintypes.DWORD, wintypes.BOOL, wintypes.DWORD
]
kernel.OpenProcess.restype = wintypes.HANDLE

kernel.CloseHandle.argtypes = [wintypes.HANDLE]
kernel.CloseHandle.restype = wintypes.BOOL

kernel.GetApplicationUserModelId.argtypes = [
    wintypes.HANDLE,
    ctypes.POINTER(wintypes.UINT),
    wintypes.LPWSTR,
]
kernel.GetApplicationUserModelId.restype = wintypes.LONG


def application_id(pid):
    handle = kernel.OpenProcess(0x1000, False, pid)

    if not handle:
        return None

    try:
        size = wintypes.UINT(0)

        code = kernel.GetApplicationUserModelId(
            handle, ctypes.byref(size), None
        )

        if code != 122 or not 0 < size.value <= 1024:
            return None

        buffer = ctypes.create_unicode_buffer(size.value)

        code = kernel.GetApplicationUserModelId(
            handle, ctypes.byref(size), buffer
        )

        return buffer.value if code == 0 else None

    finally:
        kernel.CloseHandle(handle)


def process_identity(pid):
    process = psutil.Process(pid)

    return {
        "pid": pid,
        "created": process.create_time(),
        "executable": process.exe(),
        "application_id": application_id(pid),
    }


def identify_window(hwnd):
    if not win32gui.IsWindow(hwnd):
        raise RuntimeError("Window no longer exists")

    if not win32gui.IsWindowVisible(hwnd):
        raise RuntimeError("Window is not visible")

    _, pid = win32process.GetWindowThreadProcessId(hwnd)

    return {
        "hwnd": hwnd,
        "title": win32gui.GetWindowText(hwnd),
        "class": win32gui.GetClassName(hwnd),
        "process": process_identity(pid),
        "foreground": (
            win32gui.GetForegroundWindow() == hwnd
        ),
        "minimized": bool(win32gui.IsIconic(hwnd)),
    }


def window_inventory():
    windows = []

    def inspect(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return

            if not win32gui.GetWindowText(hwnd):
                return

            windows.append(identify_window(hwnd))

        except Exception:
            pass

    win32gui.EnumWindows(inspect, None)

    return windows


def same_window(expected, actual):
    return (
        expected["hwnd"] == actual["hwnd"]
        and expected["class"] == actual["class"]
        and expected["process"] == actual["process"]
    )


def verify_application(app_id, timeout=10):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        matches = []

        for window in window_inventory():
            actual_id = window["process"]["application_id"]

            if actual_id and actual_id.casefold() == app_id.casefold():
                matches.append(window)

        if len(matches) == 1:
            return matches[0]

        time.sleep(0.3)

    return None


class WindowObserver:
    TYPES = {
        "Button", "Edit", "Document", "Text",
        "ComboBox", "CheckBox", "RadioButton",
        "ListItem", "TabItem", "MenuItem",
        "Slider", "TreeItem", "Hyperlink",
        "Pane", "Group",
    }

    def __init__(self, identity):
        self.identity = identity

    def guard(self):
        actual = identify_window(self.identity["hwnd"])

        if not same_window(self.identity, actual):
            raise RuntimeError("Window identity changed")

        if actual["minimized"]:
            raise RuntimeError("Window is minimized")

        return actual

    def observe(self):
        actual = self.guard()

        window = Desktop(backend="uia").window(
            handle=actual["hwnd"]
        )

        controls = []

        for control in window.descendants(depth=6)[:500]:
            try:
                info = control.element_info

                if info.process_id != actual["process"]["pid"]:
                    continue

                if info.control_type not in self.TYPES:
                    continue

                if not control.is_visible():
                    continue

                if bool(info.element.CurrentIsPassword):
                    continue

                # Do not collect document or input contents.
                name = (
                    "" if info.control_type in {
                        "Edit", "Document", "Text"
                    }
                    else str(info.name or "")[:120]
                )

                controls.append({
                    "id": str(len(controls) + 1),
                    "type": info.control_type,
                    "name": name,
                    "automation_id": str(
                        info.automation_id or ""
                    )[:120],
                    "enabled": control.is_enabled(),
                })

                if len(controls) >= 100:
                    break

            except Exception:
                continue

        self.guard()

        return {
            "snapshot_id": uuid4().hex,
            "window": actual,
            "controls": controls,
            "control_count": len(controls),
            "observed_at": time.time(),
        }
