"""Shared assistant deep research integration."""

from uuid import uuid4

from agents.research.deep import DeepResearch


def execute_deep_research(inference, question, journal):
    task_id = uuid4().hex

    journal.record(
        task_id, "deep_research", "executing"
    )

    try:
        result = DeepResearch(inference).research(question)

        sources = result.get("sources", [])

        answer = result.get("answer") or (
            "I could not retrieve sufficient research evidence."
        )

        if result["status"] == "citations_unverified":
            answer = (
                "Citation validation was unsuccessful.\n\n"
                + answer
            )

        if sources:
            answer += "\n\nSources:\n"

            for source in sources:
                answer += (
                    f"[{source['id']}] {source['title']}\n"
                    f"{source['url']}\n"
                )

        journal.record(
            task_id,
            "deep_research",
            result["status"],
            {
                "queries": result["queries"],
                "sources": sources,
                "candidate_count": result["candidate_count"],
            },
        )

        return {
            "response": answer,
            "model": "local-deep-research",
            "task_id": task_id,
            "research": result,
        }

    except Exception as exc:
        journal.record(
            task_id,
            "deep_research",
            "failed",
            {"error_type": type(exc).__name__},
        )

        return {
            "response": "Deep research could not be completed.",
            "model": "local-deep-research",
            "task_id": task_id,
            "research": {
                "status": "failed",
                "error_type": type(exc).__name__,
            },
        }
