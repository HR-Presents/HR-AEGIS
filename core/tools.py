"""Registered and explicitly authorized execution capabilities."""

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Tool:
    name: str
    execute: Callable
    verify: Callable
    read_only: bool = True


class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, tool):
        if tool.name in self._tools:
            raise ValueError("Duplicate tool")

        self._tools[tool.name] = tool

    def get(self, name):
        if name not in self._tools:
            raise ValueError("Unknown capability")

        return self._tools[name]

    def names(self):
        return tuple(sorted(self._tools))
