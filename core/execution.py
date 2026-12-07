"""Authorized execution and evidence verification."""

from uuid import uuid4


class ExecutionEngine:
    def __init__(self, registry, journal):
        self.registry = registry
        self.journal = journal

    def run(self, capability, authorized_capabilities):
        task_id = uuid4().hex

        self.journal.record(
            task_id, capability, "planned"
        )

        try:
            tool = self.registry.get(capability)

            if capability not in authorized_capabilities:
                raise PermissionError("Capability not authorized")

            if not tool.read_only:
                raise PermissionError(
                    "Write capabilities are not enabled"
                )

            self.journal.record(
                task_id, capability, "executing"
            )

            evidence = tool.execute()

            verified = tool.verify(evidence) is True

            status = "verified" if verified else "unverified"

            self.journal.record(
                task_id, capability, status, evidence
            )

            return {
                "task_id": task_id,
                "capability": capability,
                "status": status,
                "evidence": evidence,
            }

        except Exception as exc:
            evidence = {
                "error_type": type(exc).__name__
            }

            self.journal.record(
                task_id, capability, "failed", evidence
            )

            return {
                "task_id": task_id,
                "capability": capability,
                "status": "failed",
                "evidence": evidence,
            }
