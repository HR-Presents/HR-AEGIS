"""Bounded observation-driven autonomous execution."""

import time

from agents.windows.native import check_cancel
from agents.windows.interaction_planner import InteractionPlanner


class AutonomousExecutor:

    def __init__(self, inference, session):
        self.planner = InteractionPlanner(inference)
        self.session = session

    def execute(self, steps, verify):
        if not isinstance(steps, list):
            raise ValueError("Invalid task steps")

        if not 1 <= len(steps) <= 20:
            raise ValueError("Task exceeds action limit")

        history = []
        started = time.monotonic()

        try:
            snapshot = self.session.observe()

            for step in steps:
                check_cancel()

                if time.monotonic() - started > 120:
                    raise RuntimeError("Task deadline exceeded")

                objective = step["objective"]
                allowed = step["allowed"]

                candidates = [
                    item
                    for item in snapshot["elements"]
                    if item["automation_id"] in allowed
                    and item.get("enabled", True) is True
                ]

                if not candidates:
                    raise RuntimeError(
                        "Authorized control unavailable"
                    )

                # Avoid inference when authorization leaves
                # exactly one possible action.
                if len(candidates) == 1:
                    selected = candidates[0]
                else:
                    selected = self.planner.select(
                        objective, candidates
                    )

                if selected is None:
                    raise RuntimeError("Planner stopped")

                # Authorization is independent of the model.
                matches = [
                    item for item in candidates
                    if item["id"] == selected["id"]
                    and item["automation_id"] in allowed
                ]

                if len(matches) != 1:
                    raise PermissionError(
                        "Action outside task scope"
                    )

                # Refresh observation after model inference.
                fresh = self.session.observe()

                current = [
                    item for item in fresh["elements"]
                    if item["automation_id"]
                        == selected["automation_id"]
                    and item["type"] == selected["type"]
                    and item["name"] == selected["name"]
                    and item.get("enabled", True) is True
                ]

                if len(current) != 1:
                    raise RuntimeError(
                        "Control changed during planning"
                    )

                check_cancel()

                if time.monotonic() - started > 120:
                    raise RuntimeError("Task deadline exceeded")

                entry = {
                    "objective": objective,
                    "control": current[0]["automation_id"],
                    "status": "attempting",
                }

                history.append(entry)

                result = self.session.invoke(
                    fresh["snapshot_id"],
                    current[0]["id"],
                    authorized=True,
                )

                entry["status"] = result["status"]

                if result["status"] not in {
                    "invoked", "verified"
                }:
                    raise RuntimeError(
                        "Intermediate action was not confirmed"
                    )

                snapshot = result["observation"]

            check_cancel()

            evidence = verify()

            verified = evidence.get("verified") is True

            return {
                "status": (
                    "verified" if verified else "unverified"
                ),
                "history": history,
                "evidence": evidence,
                "seconds": round(
                    time.monotonic() - started, 3
                ),
            }

        except Exception as exc:
            return {
                "status": "incomplete",
                "history": history,
                "error": type(exc).__name__,
                "reason": str(exc)[:200],
                "seconds": round(
                    time.monotonic() - started, 3
                ),
            }
