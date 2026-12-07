"""Shared assistant research integration."""

from uuid import uuid4

from agents.research.agent import ResearchAgent
from agents.research.discovery import SearchDiscovery


def execute_research(inference, query, journal):
    task_id = uuid4().hex

    journal.record(task_id, "research", "planned")

    from agents.research.browser_discovery import create_discovery
    discovery = create_discovery()

    try:
        journal.record(task_id, "research", "executing")

        agent = ResearchAgent(
            inference,
            search_provider=discovery.discover,
        )

        result = agent.research(query)
        result["discovery"] = discovery.history

        answer = result["answer"]

        if result["status"] == "citations_unverified":
            answer = (
                "The citation references could not be "
                "validated.\n\n" + answer
            )

        if result["sources"]:
            answer += "\n\nSources:\n"

            for item in result["sources"]:
                answer += (
                    f"[{item['id']}] "
                    f"{item['title']}\n"
                    f"{item['url']}\n"
                )

        journal.record(
            task_id,
            "research",
            result["status"],
            {
                "sources": result["sources"],
                "discovery": discovery.history,
            },
        )

        return {
            "response": answer,
            "model": "local-research-agent",
            "task_id": task_id,
            "research": result,
        }

    except Exception as exc:
        journal.record(
            task_id,
            "research",
            "failed",
            {"error_type": type(exc).__name__},
        )

        return {
            "response": (
                "Research could not be completed. "
                "I could not verify a reliable answer."
            ),
            "model": "local-research-agent",
            "task_id": task_id,
            "research": {
                "status": "failed",
                "error_type": type(exc).__name__,
            },
        }
