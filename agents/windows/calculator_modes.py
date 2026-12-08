"""Bounded Calculator navigation with verified mode changes."""

import time

from agents.windows.native import (
    guard, check_cancel,
)
from agents.windows.workflow_intent import MODES


MODE_CONTROLS = {
    "Standard": "Standard",
    "Scientific": "Scientific",
    "Programmer": "Programmer",
    "Date Calculation": "Date",
}


def unique_control(elements, automation_id, types):
    matches = [
        element for element in elements
        if element["automation_id"] == automation_id
        and element["type"] in types
        and element.get("enabled", False) is True
    ]

    if len(matches) > 1:
        raise RuntimeError("Ambiguous control")

    return matches[0] if matches else None


def wait_control(
    session, native_identity, automation_id,
    types, timeout=4,
):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        check_cancel()
        guard(native_identity, foreground=True)

        snapshot = session.observe()

        element = unique_control(
            snapshot["elements"], automation_id, types
        )

        if element is not None:
            return snapshot, element

        time.sleep(0.15)

    raise RuntimeError("Requested control unavailable")


def verify_mode(session, native_identity, mode):
    from pywinauto import Desktop

    deadline = time.monotonic() + 4

    while time.monotonic() < deadline:
        check_cancel()
        guard(native_identity, foreground=True)

        window = Desktop(backend="uia").window(
            handle=native_identity["hwnd"]
        )

        matches = []

        for control in window.descendants(depth=8)[:500]:
            try:
                info = control.element_info

                if (
                    info.process_id
                    != native_identity["content"]["pid"]
                ):
                    continue

                if info.automation_id != "Header":
                    continue

                if not control.is_visible():
                    continue

                if info.element.CurrentIsPassword:
                    continue

                matches.append(
                    str(info.name or "").strip().casefold()
                )

            except Exception:
                continue

        if matches == [mode.casefold()]:
            return True

        time.sleep(0.15)

    return False


def execute_mode(request, session, native_identity):
    mode = request.get("mode")

    if request.get("application") != "calculator":
        raise PermissionError("Application outside scope")

    if mode not in MODES.values():
        raise PermissionError("Unsupported Calculator mode")

    history = []

    guard(native_identity, foreground=True)

    if verify_mode(session, native_identity, mode):
        return {
            "status": "verified",
            "mode": mode,
            "already_satisfied": True,
            "history": history,
        }

    snapshot, menu = wait_control(
        session,
        native_identity,
        "NavigationMenu",
        {"Button", "MenuItem"},
    )

    guard(native_identity, foreground=True)

    result = session.invoke(
        snapshot["snapshot_id"],
        menu["id"],
        authorized=True,
    )

    history.append({
        "action": "open_navigation",
        "status": result["status"],
    })

    if result["status"] not in {"invoked", "verified"}:
        return {
            "status": "incomplete",
            "history": history,
        }

    snapshot, target = wait_control(
        session,
        native_identity,
        MODE_CONTROLS[mode],
        {"ListItem", "MenuItem", "Button"},
    )

    if target["name"].strip().casefold() != mode.casefold():
        raise RuntimeError("Mode label mismatch")

    guard(native_identity, foreground=True)

    if target["type"] == "ListItem":
        result = session.perform(
            snapshot["snapshot_id"],
            target["id"],
            "select",
            authorized=True,
        )
    else:
        result = session.invoke(
            snapshot["snapshot_id"],
            target["id"],
            authorized=True,
        )

    history.append({
        "action": "select_mode",
        "status": result["status"],
    })

    verified = (
        result["status"] in {"invoked", "verified"}
        and verify_mode(session, native_identity, mode)
    )

    return {
        "status": "verified" if verified else "unverified",
        "mode": mode,
        "history": history,
    }
