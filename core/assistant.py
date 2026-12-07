"""Shared voice and chatbot intelligence."""

from collections import deque

from core.tools import ToolRegistry
from core.journal import TaskJournal
from core.execution import ExecutionEngine
from core.capabilities import register_capabilities
from core.router import route_instruction


SYSTEM = (
    "You are A.E.G.I.S., developed by HR-Presents. "
    "You are a helpful local AI assistant. "
    "Respond naturally, accurately and concisely. "
    "Never claim to perform an action without verified evidence."
)


class AssistantSession:
    def __init__(self, inference, voice=False, journal=None):
        self.inference = inference
        self.voice = voice
        self.history = deque(maxlen=8)

        registry = ToolRegistry()
        register_capabilities(registry)

        self.execution = ExecutionEngine(
            registry,
            journal if journal is not None else TaskJournal(),
        )

    def remember(self, message, answer):
        self.history.append({
            "role": "user",
            "content": message,
        })

        self.history.append({
            "role": "assistant",
            "content": answer,
        })

    def respond(self, message):
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Empty instruction")

        from agents.coding.intent import programming_objective
        from core.programming import execute_programming

        objective = programming_objective(message)

        if objective is not None:
            result = execute_programming(
                self.inference,
                objective,
                self.execution.journal,
            )

            self.remember(message, result["response"])
            return result

        from agents.research.intent import research_objective
        from core.research import execute_research

        query = research_objective(message)

        if query is not None:
            result = execute_research(
                self.inference,
                query,
                self.execution.journal,
            )

            self.remember(message, result["response"])
            return result

        from agents.windows.intent import desktop_plan

        if desktop_plan(message) is not None:
            from core.windows import execute_desktop

            result = execute_desktop(
                message, self.execution.journal
            )

            self.remember(message, result["response"])
            return result

        from agents.windows.planner import eligible

        if eligible(message):
            from core.desktop_planning import execute_planned_desktop

            result = execute_planned_desktop(
                self.inference,
                message,
                self.execution.journal,
            )

            self.remember(message, result["response"])
            return result

        from agents.windows.observation_intent import observation_request

        if observation_request(message) is not None:
            from core.observation import execute_observation

            result = execute_observation(
                message,
                self.execution.journal,
            )

            self.remember(message, result["response"])
            return result

        from agents.research.deep_intent import deep_research_objective

        deep_question = deep_research_objective(message)

        if deep_question is not None:
            from core.deep_research import execute_deep_research

            result = execute_deep_research(
                self.inference,
                deep_question,
                self.execution.journal,
            )

            self.remember(message, result["response"])
            return result

        from agents.coding.project_intent import project_objective

        project_goal = project_objective(message)

        if project_goal is not None:
            from core.project_engineering import execute_project

            result = execute_project(
                self.inference,
                project_goal,
                self.execution.journal,
            )

            self.remember(message, result["response"])
            return result

        capability = route_instruction(message)

        if capability:
            task = self.execution.run(
                capability,
                authorized_capabilities={capability},
            )

            if task["status"] == "verified":
                data = task["evidence"]

                answer = (
                    f"Your computer runs {data['operating_system']} "
                    f"{data['release']}, with "
                    f"{data['logical_processors']} logical processors "
                    f"and {data['memory_total_gib']} gigabytes of RAM. "
                    f"{data['memory_available_gib']} gigabytes "
                    "are currently available."
                )
            else:
                answer = (
                    "I could not verify the requested system information."
                )

            self.remember(message, answer)

            return {
                "response": answer,
                "model": "deterministic-tool",
                "task": task,
            }

        system = SYSTEM

        if self.voice:
            system += (
                " Use one to three short sentences "
                "in plain spoken English without markdown."
            )

        while True:
            messages = [
                {"role": "system", "content": system},
                *self.history,
                {"role": "user", "content": message},
            ]

            try:
                self.inference.build_payload(messages)
                break

            except ValueError:
                if not self.history:
                    raise

                self.history.popleft()
                self.history.popleft()

        result = self.inference.chat(messages)

        self.remember(message, result["response"])

        return result


def respond(inference, message):
    return AssistantSession(inference).respond(message)



