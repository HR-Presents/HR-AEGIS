import json
import tempfile
import unittest

from agents.coding.workspace import CodingWorkspace
from agents.coding.project_revisions import ProjectRevisions
from agents.coding.project_runner import (
    build_bundle,
    execution_passed,
)
from agents.coding.project_quality import ProjectQuality


FILES = {
    "maths.py": "def add(a,b): return a+b\n",
    "main.py": "from maths import add\nprint(add(2,3))\n",
}


def make_project(root):
    workspace = CodingWorkspace(root)

    records = [
        workspace.write(name, content, None)
        for name, content in FILES.items()
    ]

    workspace.write(
        "manifest.json",
        json.dumps({
            "objective": "Addition calculator",
            "files": records,
            "runtime_tested": False,
        }),
        None,
    )

    return workspace


def execution(success):
    return {
        "status": "completed" if success else "failed",
        "exit_code": 0 if success else 1,
        "cleanup_confirmed": True,
        "stdout": "",
        "stderr": "" if success else "TypeError",
    }


class FakeRunner:

    def __init__(self, results):
        self.results = iter(results)

    def run(self, files, acceptance=None):
        return next(self.results)


class FakeInference:

    def chat(self, messages):
        return {
            "response": json.dumps({
                "path": "maths.py",
                "content": "def add(a,b): return sum((a,b))\n",
            })
        }


class QualityTests(unittest.TestCase):

    def test_bundle(self):
        compile(build_bundle(FILES), "bundle.py", "exec")

    def test_acceptance_bundle(self):
        compile(
            build_bundle(FILES, "assert True"),
            "bundle.py",
            "exec",
        )

    def test_unsafe_filename(self):
        with self.assertRaises(ValueError):
            build_bundle({
                "../bad.py": "print(1)",
                "main.py": "print(2)",
            })

    def test_missing_entrypoint(self):
        with self.assertRaises(ValueError):
            build_bundle({
                "a.py": "print(1)",
                "b.py": "print(2)",
            })

    def test_execution_status(self):
        self.assertTrue(execution_passed(execution(True)))
        self.assertFalse(execution_passed(execution(False)))

    def test_persistent_revision(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = make_project(root)

            revision = ProjectRevisions(
                workspace
            ).checkpoint(["maths.py"])

            reopened = ProjectRevisions(
                CodingWorkspace(root)
            )

            self.assertEqual(
                reopened.load(revision)["revision_id"],
                revision,
            )

    def test_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = make_project(root)
            revisions = ProjectRevisions(workspace)

            before = workspace.read("maths.py")
            revision = revisions.checkpoint(["maths.py"])

            changed = workspace.write(
                "maths.py",
                "def add(a,b): return 0",
                before["sha256"],
            )

            revisions.restore(
                revision,
                {"maths.py": changed["sha256"]},
            )

            self.assertEqual(
                workspace.read("maths.py")["sha256"],
                before["sha256"],
            )

    def test_stale_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = make_project(root)
            revisions = ProjectRevisions(workspace)

            revision = revisions.checkpoint(["maths.py"])

            with self.assertRaises(RuntimeError):
                revisions.restore(
                    revision,
                    {"maths.py": "invalid"},
                )

    def test_repair_success(self):
        with tempfile.TemporaryDirectory() as root:
            make_project(root)

            result = ProjectQuality(
                FakeInference(),
                FakeRunner([
                    execution(False),
                    execution(True),
                ]),
            ).verify(root)

            self.assertEqual(
                result["status"], "execution_passed"
            )

    def test_failed_repair_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = make_project(root)
            before = workspace.read("maths.py")["sha256"]

            result = ProjectQuality(
                FakeInference(),
                FakeRunner([
                    execution(False),
                    execution(False),
                ]),
            ).verify(root, max_repairs=1)

            self.assertEqual(
                result["status"],
                "repair_failed_rolled_back",
            )

            self.assertEqual(
                workspace.read("maths.py")["sha256"],
                before,
            )

    def test_acceptance_failure(self):
        with tempfile.TemporaryDirectory() as root:
            make_project(root)

            result = ProjectQuality(
                FakeInference(),
                FakeRunner([
                    execution(False),
                ]),
            ).verify(
                root,
                acceptance="assert False",
                max_repairs=0,
            )

            self.assertFalse(result["runtime_tested"])
            self.assertEqual(
                result["status"], "execution_unverified"
            )
            self.assertEqual(
                result["history"][0]["phase"], "acceptance"
            )


if __name__ == "__main__":
    unittest.main()
