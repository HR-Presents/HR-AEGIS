"""Shared voice and chatbot intelligence."""

from collections import deque

from core.semantic import (
    normalize_instruction,
    operational_request,
    select_capability,
)

from core.tools import ToolRegistry
from core.journal import TaskJournal
from core.execution import ExecutionEngine
from core.capabilities import register_capabilities
from core.router import route_instruction
from core.intelligence import (
    CAPABILITIES,
    IDENTITY_CONTEXT,
    capability_question,
    system_intent,
)


SYSTEM = (
    "You are A.E.G.I.S., developed by HR-Presents. "
    "You are a helpful local AI assistant. "
    "Respond naturally, accurately and concisely. "
    "Never claim to perform an action without verified evidence. "
    "Never estimate the user's actual hardware, software, files, "
    "running applications or current system readings. "
    "If local evidence is unavailable, say so explicitly."
)


class AssistantSession:
    def __init__(self, inference, voice=False, journal=None, memory=None):
        self.inference = inference
        self.voice = voice
        self.history = deque(maxlen=8)
        self.memory = memory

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
        from core.cancellation import checkpoint

        checkpoint()
        return self._respond_instruction(message)

    def _respond_instruction(self, message):
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Empty instruction")

        message = normalize_instruction(message)

        from security.instruction_guard import rejection_reason

        rejection = rejection_reason(message)

        if rejection is not None:
            return {
                "response": rejection + " No action was executed.",
                "model": "authorization-guard",
                "task": {"status": "rejected"},
            }

        if self.memory is not None:
            from memory.commands import handle_memory

            memory_result = handle_memory(self.memory, message)

            if memory_result is not None:
                self.history.clear()
                return memory_result

        if capability_question(message):
            self.remember(message, CAPABILITIES)
            return {
                "response": CAPABILITIES,
                "model": "capability-awareness",
            }

        from core.dynamic_planner import execute as execute_diagnostics

        diagnostic = execute_diagnostics(self, message)
        if diagnostic is not None:
            self.remember(message, diagnostic["response"])
            return diagnostic

        from agents.coding.project_editor import execute_modification

        modification = execute_modification(self, message)

        if modification is not None:
            self.remember(message, modification["response"])
            return modification

        from core.coordinator import coordinate

        coordinated = coordinate(self, message)

        if coordinated is not None:
            self.remember(message, coordinated["response"])
            return coordinated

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

        from core.windows_dispatch import dispatch_windows

        result = dispatch_windows(
            self.inference,
            message,
            self.execution.journal,
        )

        if result is not None:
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

        from core.semantic_objective import execute as execute_objective

        objective_result = execute_objective(self, message)

        if objective_result is not None:
            self.remember(message, objective_result["response"])
            return objective_result

        capability = route_instruction(message)

        if capability is None and system_intent(
            message, self.inference
        ):
            capability = "system_information"

        if capability is None and operational_request(message):
            selected = select_capability(
                message, self.inference
            )

            if selected == "system_information":
                capability = selected

            elif selected in {"gpu", "hardware", "inventory"}:
                from core.native_windows import execute_native

                result = execute_native(
                    {"action": selected},
                    self.execution.journal,
                )

                self.remember(message, result["response"])
                return result

            else:
                answer = (
                    "I could not establish a supported action "
                    "for this request. No additional action was "
                    "executed, and I will not invent system readings."
                )

                self.remember(message, answer)

                return {
                    "response": answer,
                    "model": "capability-guard",
                }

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
                    f"and {data['memory_total_gib']} GiB of RAM. "
                    f"{data['memory_available_gib']} GiB "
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

        system = SYSTEM + ' ' + IDENTITY_CONTEXT

        from memory.context import memory_context

        contextual_memory = memory_context(
            self.memory, message
        )

        if self.voice:
            system += (
                " This is a spoken conversation. "
                "Answer directly in one to three short sentences. "
                "Do not use headings, markdown, numbered lists "
                "or lengthy introductions. Finish your thought."
            )

        from runtime.inference import LocalInference
        from runtime.performance import response_budget

        local_runtime = isinstance(
            self.inference, LocalInference
        )

        budget = (
            response_budget(self.inference.profile, self.voice)
            if local_runtime else None
        )

        while True:
            messages = [
                {"role": "system", "content": system + contextual_memory},
                *self.history,
                {"role": "user", "content": message},
            ]

            try:
                if local_runtime:
                    self.inference.build_payload(
                        messages, max_tokens=budget
                    )
                else:
                    self.inference.build_payload(messages)
                break

            except ValueError:
                if contextual_memory:
                    contextual_memory = ""
                    continue

                if not self.history:
                    raise

                self.history.popleft()
                self.history.popleft()

        if local_runtime:
            result = self.inference.chat(
                messages, max_tokens=budget
            )

            if result.get("done_reason") == "length":
                import re

                answer = result["response"].strip()

                endings = list(re.finditer(
                    r"[.!?](?=\s|$)", answer
                ))

                if endings and endings[-1].end() >= len(answer) // 2:
                    answer = answer[:endings[-1].end()]

                if self.voice:
                    answer += " Ask me to continue if you need more."
                else:
                    answer += "\n\n(Response limit reached. Ask me to continue.)"

                result["response"] = answer
        else:
            result = self.inference.chat(messages)

        self.remember(message, result["response"])

        return result


def respond(inference, message):
    return AssistantSession(inference).respond(message)



