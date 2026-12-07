"""Native application identity and execution."""

import ctypes
import os
import subprocess
import time
import threading

from pathlib import Path

import psutil
import win32gui
import win32process

from pywinauto import Desktop


LOCK = threading.RLock()

WINDOWS = Path(os.environ["SystemRoot"]).resolve()
PACKAGES = Path(os.environ["ProgramFiles"]) / "WindowsApps"

APPLICATIONS = {
    "notepad": (
        "notepad.exe",
        {"notepad.exe"},
        "microsoft.windowsnotepad_",
    ),
    "calculator": (
        "calc.exe",
        {"calculatorapp.exe", "calculator.exe"},
        "microsoft.windowscalculator_",
    ),
    "paint": (
        "mspaint.exe",
        {"mspaint.exe"},
        "microsoft.paint_",
    ),
    "explorer": (
        "explorer.exe",
        {"explorer.exe"},
        None,
    ),
}


def check_cancel():
    if ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000:
        raise RuntimeError("Escape cancellation")


def trusted_process(pid, application):
    process = psutil.Process(pid)
    path = Path(process.exe()).resolve()

    _, names, package = APPLICATIONS[application]

    if path.name.lower() not in names:
        return None

    trusted = path.parent == WINDOWS / "System32"

    if application == "explorer":
        trusted = path == WINDOWS / "explorer.exe"

    if package and path.is_relative_to(PACKAGES):
        folder = path.relative_to(PACKAGES).parts[0].lower()

        trusted = (
            folder.startswith(package)
            and folder.endswith("_8wekyb3d8bbwe")
        )

    if not trusted:
        return None

    return {
        "pid": pid,
        "created": process.create_time(),
        "executable": str(path),
    }


def identify(hwnd, application):
    if not win32gui.IsWindow(hwnd):
        return None

    if not win32gui.IsWindowVisible(hwnd):
        return None

    _, pid = win32process.GetWindowThreadProcessId(hwnd)

    process = psutil.Process(pid)

    owner = trusted_process(pid, application)

    content = owner

    if owner is None and application == "calculator":
        path = Path(process.exe()).resolve()

        if path != WINDOWS / "System32" / "ApplicationFrameHost.exe":
            return None

        window = Desktop(backend="uia").window(handle=hwnd)

        candidates = {}

        for control in window.descendants(
            control_type="Text", depth=8
        )[:250]:

            if control.element_info.automation_id != "CalculatorResults":
                continue

            if not control.is_visible():
                continue

            child_pid = control.element_info.process_id

            child = trusted_process(
                child_pid, application
            )

            if child:
                candidates[child_pid] = child

        if len(candidates) != 1:
            return None

        content = next(iter(candidates.values()))

        owner = {
            "pid": pid,
            "created": process.create_time(),
            "executable": str(path),
        }

    if owner is None:
        return None

    if application == "explorer":
        if win32gui.GetClassName(hwnd) not in {
            "CabinetWClass", "ExploreWClass"
        }:
            return None

    if not win32gui.GetWindowText(hwnd):
        return None

    return {
        "application": application,
        "hwnd": hwnd,
        "owner": owner,
        "content": content,
    }


def discover(application):
    if application not in APPLICATIONS:
        raise PermissionError("Unsupported application")

    windows = []

    def collect(hwnd, unused):
        try:
            identity = identify(hwnd, application)

            if identity:
                windows.append(identity)

        except Exception:
            pass

        return True

    win32gui.EnumWindows(collect, None)

    return windows


def guard(identity, foreground=False):
    check_cancel()

    current = identify(
        identity["hwnd"],
        identity["application"],
    )

    if current != identity:
        raise RuntimeError("Window identity changed")

    if foreground:
        if win32gui.GetForegroundWindow() != identity["hwnd"]:
            raise RuntimeError("Foreground changed")


def launch(application, require_new=False):
    check_cancel()

    if application not in APPLICATIONS:
        raise PermissionError("Application outside scope")

    before = {
        item["hwnd"] for item in discover(application)
    }

    executable = APPLICATIONS[application][0]

    path = (
        WINDOWS / executable
        if application == "explorer"
        else WINDOWS / "System32" / executable
    )

    packaged_apps = {
        "paint": "Microsoft.Paint_8wekyb3d8bbwe!App",
        "notepad": "Microsoft.WindowsNotepad_8wekyb3d8bbwe!App",
        "calculator": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App",
    }

    if path.is_file():
        arguments = [str(path)]

        if application == "notepad" and require_new:
            arguments.append("/new")

        subprocess.Popen(
            arguments,
            shell=False,
        )

    elif application in packaged_apps:
        explorer = WINDOWS / "explorer.exe"

        if not explorer.is_file():
            raise FileNotFoundError(str(explorer))

        subprocess.Popen(
            [
                str(explorer),
                "shell:AppsFolder" + chr(92) + packaged_apps[application],
            ],
            shell=False,
        )

    else:
        raise FileNotFoundError(str(path))

    deadline = time.monotonic() + 15

    while time.monotonic() < deadline:
        check_cancel()

        windows = discover(application)

        fresh = [
            item for item in windows
            if item["hwnd"] not in before
        ]

        if len(fresh) == 1:
            guard(fresh[0])
            return fresh[0]

        if len(fresh) > 1:
            raise RuntimeError("Ambiguous new windows")

        if not require_new:
            active = [
                item for item in windows
                if item["hwnd"] == win32gui.GetForegroundWindow()
            ]

            if len(active) == 1:
                guard(active[0], foreground=True)
                return active[0]

        time.sleep(0.25)

    raise RuntimeError("Application window not verified")


def write_notepad(text):
    from uuid import uuid4

    if not isinstance(text, str):
        raise ValueError("Invalid text")

    if not 1 <= len(text) <= 1000:
        raise ValueError("Invalid text length")

    if any(ord(c) < 32 for c in text):
        raise ValueError("Control characters prohibited")

    check_cancel()

    directory = Path(".runtime/documents").absolute()
    directory.mkdir(parents=True, exist_ok=True)

    document = directory / ("AEGIS-" + uuid4().hex[:12] + ".txt")

    with document.open("x", encoding="utf-8"):
        pass

    executable = WINDOWS / "System32" / "notepad.exe"

    if not executable.is_file():
        raise FileNotFoundError(str(executable))

    subprocess.Popen(
        [str(executable), str(document)],
        shell=False,
    )

    deadline = time.monotonic() + 20
    identity = None
    editor = None
    diagnostics = "Waiting for document"

    while time.monotonic() < deadline:
        check_cancel()

        candidates = [
            item for item in discover("notepad")
            if document.stem.lower() in
            win32gui.GetWindowText(item["hwnd"]).lower()
        ]

        if len(candidates) != 1:
            time.sleep(0.25)
            continue

        candidate = candidates[0]

        if win32gui.GetForegroundWindow() != candidate["hwnd"]:
            diagnostics = "Target document not foreground"
            time.sleep(0.25)
            continue

        guard(candidate, foreground=True)

        window = Desktop(backend="uia").window(
            handle=candidate["hwnd"]
        )

        editors = []

        for control in window.descendants(
            control_type="Document"
        ):
            try:
                info = control.element_info

                if info.process_id != candidate["content"]["pid"]:
                    continue

                if info.class_name != "RichEditD2DPT":
                    continue

                if not control.is_visible() or not control.is_enabled():
                    continue

                if info.element.CurrentIsPassword:
                    continue

                value = control.iface_value

                if value.CurrentIsReadOnly:
                    continue

                if value.CurrentValue != "":
                    continue

                editors.append(control)

            except Exception:
                continue

        diagnostics = "Blank editor candidates: " + str(len(editors))

        if len(editors) == 1:
            identity = candidate
            editor = editors[0]
            break

        time.sleep(0.25)

    if identity is None or editor is None:
        raise RuntimeError(diagnostics)

    guard(identity, foreground=True)

    if document.stem.lower() not in win32gui.GetWindowText(
        identity["hwnd"]
    ).lower():
        raise RuntimeError("Target document changed")

    value = editor.iface_value

    if value.CurrentIsReadOnly or value.CurrentValue != "":
        raise RuntimeError("Editor is no longer blank and writable")

    value.SetValue(text)

    deadline = time.monotonic() + 3

    while time.monotonic() < deadline:
        guard(identity, foreground=True)

        if document.stem.lower() not in win32gui.GetWindowText(
            identity["hwnd"]
        ).lower():
            raise RuntimeError("Target document changed")

        if value.CurrentValue == text:
            return {
                "application": "notepad",
                "hwnd": identity["hwnd"],
                "document": str(document),
                "characters_written": len(text),
                "verified": True,
                "saved": False,
            }

        time.sleep(0.1)

    raise RuntimeError("Exact text verification failed")
