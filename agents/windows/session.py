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

    def __init__(self, identity, native_identity=None):
        self.identity = identity
        self.native_identity = native_identity

        if native_identity is not None:
            from agents.windows.native import guard

            if native_identity["hwnd"] != identity["hwnd"]:
                raise PermissionError("Window binding mismatch")

            guard(native_identity)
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

        if self.native_identity is not None:
            from agents.windows.native import guard
            guard(self.native_identity)

        return actual

    def content_pid(self, actual):
        if self.native_identity is not None:
            return self.native_identity["content"]["pid"]

        return actual["process"]["pid"]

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

                if info.process_id != self.content_pid(actual):
                    continue

                if info.control_type not in {
                    "Button", "TabItem", "ListItem",
                    "MenuItem", "TreeItem", "Edit", "Document"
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
                    "enabled": True,
                    "type": info.control_type,
                    "name": (
                        "" if info.control_type in {
                            "Edit", "Document"
                        } else str(info.name or "")[:120]
                    ),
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


    def resolve_authorized(
        self, snapshot_id, element_id, authorized
    ):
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

        return control

    def perform(
        self,
        snapshot_id,
        element_id,
        operation,
        authorized=False,
        text=None,
    ):
        if operation not in {
            "select", "expand", "collapse", "write"
        }:
            raise PermissionError("Unsupported operation")

        control = self.resolve_authorized(
            snapshot_id, element_id, authorized
        )

        control_type = control.element_info.control_type
        expected = self.fingerprint(control)

        if operation == "select":
            if control_type not in {"TabItem", "ListItem"}:
                raise PermissionError("Unsupported selection")

            pattern = control.iface_selection_item

            action = pattern.Select
            verify = lambda: bool(pattern.CurrentIsSelected)

        elif operation in {"expand", "collapse"}:
            if control_type not in {"MenuItem", "TreeItem"}:
                raise PermissionError("Unsupported expansion")

            pattern = control.iface_expand_collapse

            action = (
                pattern.Expand if operation == "expand"
                else pattern.Collapse
            )

            expected_state = 1 if operation == "expand" else 0

            verify = lambda: (
                pattern.CurrentExpandCollapseState
                == expected_state
            )

        else:
            if control_type not in {"Edit", "Document"}:
                raise PermissionError("Unsupported text field")

            if not isinstance(text, str):
                raise ValueError("Invalid text")

            if not 1 <= len(text) <= 1000:
                raise ValueError("Invalid text length")

            if any(ord(c) < 32 for c in text):
                raise ValueError("Control characters prohibited")

            # Initially restrict writing to trusted Notepad.
            from agents.windows.native import identify

            identity = identify(
                self.identity["hwnd"], "notepad"
            )

            if identity is None:
                raise PermissionError(
                    "Text writing restricted to Notepad"
                )

            if control_type != "Document":
                raise PermissionError("Not a document editor")

            if control.element_info.class_name != "RichEditD2DPT":
                raise PermissionError("Unsupported document editor")

            if (
                control.element_info.process_id
                != identity["content"]["pid"]
            ):
                raise PermissionError("Editor owner mismatch")

            pattern = control.iface_value

            if pattern.CurrentIsReadOnly:
                raise PermissionError("Read-only field")

            if pattern.CurrentValue != "":
                raise PermissionError(
                    "Existing text will not be overwritten"
                )

            action = lambda: pattern.SetValue(text)
            verify = lambda: pattern.CurrentValue == text

        current = self.guard()

        if not current["foreground"]:
            raise PermissionError("Target must be foreground")

        if self.fingerprint(control) != expected:
            raise RuntimeError("Control changed")

        if control.element_info.element.CurrentIsPassword:
            raise PermissionError("Sensitive control")

        if not control.is_visible() or not control.is_enabled():
            raise RuntimeError("Control unavailable")

        if operation == "write":
            if pattern.CurrentIsReadOnly or pattern.CurrentValue != "":
                raise PermissionError("Editor state changed")

        # Single-use observation.
        self.snapshot_id = None
        self.controls.clear()

        check_cancel()
        action()

        deadline = time.monotonic() + 3

        while time.monotonic() < deadline:
            self.guard()

            if verify():
                return {
                    "status": "verified",
                    "operation": operation,
                    "observation": self.observe(),
                }

            time.sleep(0.1)

        return {
            "status": "unverified",
            "operation": operation,
        }
