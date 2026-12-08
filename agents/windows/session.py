"""Observation-grounded Windows interaction."""

import time
from uuid import uuid4

from pywinauto import Desktop

from agents.windows.universal import (
    identify_window,
    same_window,
)
from agents.windows.native import check_cancel


class InteractionSession:

    def __init__(self, identity):
        self.identity = identity
        self.snapshot_id = None
        self.controls = {}
        self.created = 0

    def guard(self):
        check_cancel()

        actual = identify_window(self.identity["hwnd"])

        if not same_window(self.identity, actual):
            raise RuntimeError("Window identity changed")

        if actual["minimized"]:
            raise RuntimeError("Target minimized")

        return actual

    def fingerprint(self, control):
        info = control.element_info

        return (
            info.process_id,
            info.control_type,
            str(info.automation_id or ""),
            str(info.class_name or ""),
            str(info.name or ""),
            tuple(info.element.GetRuntimeId()),
        )

    def activate(self):
        from agents.windows.activation import activate_window
        return activate_window(self.identity)

    def observe(self):
        actual = self.guard()

        self.snapshot_id = None
        self.controls.clear()

        window = Desktop(backend="uia").window(
            handle=actual["hwnd"]
        )

        elements = []

        for control in window.descendants(depth=8)[:500]:
            try:
                info = control.element_info

                if info.process_id != actual["process"]["pid"]:
                    continue

                if info.control_type not in {
                    "Button", "TabItem", "ListItem",
                    "MenuItem", "TreeItem"
                }:
                    continue

                if not control.is_visible():
                    continue

                if not control.is_enabled():
                    continue

                if info.element.CurrentIsPassword:
                    continue

                fingerprint = self.fingerprint(control)

                element_id = str(len(elements) + 1)

                self.controls[element_id] = (
                    control, fingerprint
                )

                elements.append({
                    "id": element_id,
                    "type": info.control_type,
                    "name": str(info.name or "")[:120],
                    "automation_id": str(
                        info.automation_id or ""
                    )[:120],
                })

                if len(elements) >= 100:
                    break

            except Exception:
                continue

        self.guard()

        self.snapshot_id = uuid4().hex
        self.created = time.monotonic()

        return {
            "snapshot_id": self.snapshot_id,
            "elements": elements,
        }

    def invoke(self, snapshot_id, element_id, authorized):
        self.guard()

        if authorized is not True:
            raise PermissionError("Action not authorized")

        if snapshot_id != self.snapshot_id:
            raise RuntimeError("Invalid snapshot")

        if time.monotonic() - self.created > 15:
            raise RuntimeError("Snapshot expired")

        if element_id not in self.controls:
            raise ValueError("Unknown element")

        control, expected = self.controls[element_id]

        if self.fingerprint(control) != expected:
            raise RuntimeError("Control identity changed")

        if not control.is_visible() or not control.is_enabled():
            raise RuntimeError("Control unavailable")

        if control.element_info.element.CurrentIsPassword:
            raise PermissionError("Sensitive control")

        # Invalidate the snapshot before performing an action.
        self.snapshot_id = None
        self.controls.clear()

        self.guard()

        control.iface_invoke.Invoke()

        time.sleep(0.3)

        return {
            "status": "invoked",
            "element_id": element_id,
            "observation": self.observe(),
        }
