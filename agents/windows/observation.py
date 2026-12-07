"""Bounded native desktop perception."""

import time
from uuid import uuid4

import win32gui

from pywinauto import Desktop

from agents.windows.native import (
    APPLICATIONS,
    discover,
    guard,
    check_cancel,
)


SUPPORTED_CONTROLS = {
    "Button",
    "Edit",
    "Document",
    "Text",
    "ComboBox",
    "CheckBox",
    "RadioButton",
    "ListItem",
    "TabItem",
    "MenuItem",
    "Slider",
    "TreeItem",
}


def applications():
    result = []

    for application in APPLICATIONS:
        check_cancel()

        for identity in discover(application):
            result.append({
                "application": application,
                "hwnd": identity["hwnd"],
                "foreground": (
                    win32gui.GetForegroundWindow()
                    == identity["hwnd"]
                ),
                "minimized": bool(
                    win32gui.IsIconic(identity["hwnd"])
                ),
            })

    return result


class DesktopObservation:

    def __init__(self, identity):
        self.identity = identity
        self.snapshot_id = None
        self.controls = {}
        self.created = 0

    def observe(self):
        check_cancel()
        guard(self.identity)

        self.controls.clear()
        self.snapshot_id = uuid4().hex

        window = Desktop(backend="uia").window(
            handle=self.identity["hwnd"]
        )

        elements = []

        for control in window.descendants(depth=8)[:500]:
            check_cancel()

            if len(elements) >= 100:
                break

            try:
                info = control.element_info

                if info.process_id != self.identity["content"]["pid"]:
                    continue

                if info.control_type not in SUPPORTED_CONTROLS:
                    continue

                if not control.is_visible():
                    continue

                if info.element.CurrentIsPassword:
                    continue

                element_id = str(len(elements) + 1)

                # Do not collect document or editable field contents.
                name = ""

                if info.control_type not in {
                    "Edit", "Document", "Text"
                }:
                    name = str(info.name or "")[:100]

                metadata = {
                    "id": element_id,
                    "type": info.control_type,
                    "name": name,
                    "automation_id": str(
                        info.automation_id or ""
                    )[:100],
                    "enabled": bool(control.is_enabled()),
                    "class": str(info.class_name or "")[:100],
                }

                self.controls[element_id] = (
                    control,
                    metadata,
                )

                elements.append(metadata)

            except Exception:
                continue

        guard(self.identity)

        self.created = time.monotonic()

        return {
            "snapshot_id": self.snapshot_id,
            "application": self.identity["application"],
            "hwnd": self.identity["hwnd"],
            "elements": elements,
            "element_count": len(elements),
        }

    def resolve(self, snapshot_id, element_id):
        check_cancel()

        if snapshot_id != self.snapshot_id:
            raise PermissionError("Snapshot mismatch")

        if time.monotonic() - self.created > 15:
            raise PermissionError("Snapshot expired")

        if element_id not in self.controls:
            raise PermissionError("Unknown element")

        guard(self.identity)

        control, metadata = self.controls[element_id]
        info = control.element_info

        if info.process_id != self.identity["content"]["pid"]:
            raise PermissionError("Element owner changed")

        if info.control_type != metadata["type"]:
            raise PermissionError("Element type changed")

        if str(info.automation_id or "")[:100] != metadata["automation_id"]:
            raise PermissionError("Element identity changed")

        if str(info.class_name or "")[:100] != metadata["class"]:
            raise PermissionError("Element class changed")

        if info.element.CurrentIsPassword:
            raise PermissionError("Sensitive element")

        if not control.is_visible() or not control.is_enabled():
            raise PermissionError("Element unavailable")

        return control
