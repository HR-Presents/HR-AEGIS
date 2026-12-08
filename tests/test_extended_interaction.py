
import unittest
from unittest.mock import Mock

from agents.windows.session import InteractionSession


class ExtendedInteractionTests(unittest.TestCase):

    def setUp(self):
        self.session = InteractionSession({"hwnd": 100})
        self.session.guard = Mock(
            return_value={"foreground": True}
        )

    def test_unknown_operation(self):
        with self.assertRaises(PermissionError):
            self.session.perform(
                "snapshot", "1", "delete", True
            )

    def test_requires_authorization(self):
        with self.assertRaises(PermissionError):
            self.session.perform(
                "snapshot", "1", "select", False
            )

    def test_invalid_snapshot(self):
        with self.assertRaises(RuntimeError):
            self.session.perform(
                "invalid", "1", "select", True
            )

    def test_unknown_control(self):
        import time

        self.session.snapshot_id = "valid"
        self.session.created = time.monotonic()

        with self.assertRaises(ValueError):
            self.session.perform(
                "valid", "999", "select", True
            )

    def test_expired_snapshot(self):
        self.session.snapshot_id = "valid"
        self.session.created = 0

        with self.assertRaises(RuntimeError):
            self.session.perform(
                "valid", "1", "select", True
            )

    def test_unsupported_control_type(self):
        control = Mock()
        control.element_info.element.GetRuntimeId.return_value = [42, 100, 1]
        control.element_info.control_type = "Button"

        self.session.resolve_authorized = Mock(
            return_value=control
        )

        with self.assertRaises(PermissionError):
            self.session.perform(
                "valid", "1", "write", True, "Hello"
            )

    def test_control_characters(self):
        control = Mock()
        control.element_info.element.GetRuntimeId.return_value = [42, 100, 1]
        control.element_info.control_type = "Document"

        self.session.resolve_authorized = Mock(
            return_value=control
        )

        with self.assertRaises(ValueError):
            self.session.perform(
                "valid", "1", "write", True, "A\nB"
            )
