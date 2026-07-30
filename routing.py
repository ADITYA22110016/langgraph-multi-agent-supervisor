"""Pure routing functions used as conditional-edge path functions.

No LLM calls here — kept deliberately separate from the node functions that
do call the LLM, so the actual branching logic (the thing that makes this a
supervisor pattern rather than a linear chain) is testable against hand-built
state dicts with no network dependency.
"""
from typing import Literal

from state import AgentState, Subtask


def next_pending_subtask(state: AgentState) -> Subtask | None:
    for subtask in state["plan"]:
        if subtask["status"] == "pending":
            return subtask
    return None


def route_after_planner(state: AgentState) -> Literal["research", "code", "synthesizer"]:
    subtask = next_pending_subtask(state)
    if subtask is None:
        return "synthesizer"
    return subtask["type"]


def route_after_review(state: AgentState) -> Literal["code", "planner"]:
    if state["review_verdict"] == "fail" and state["iteration"] < state["max_iterations"]:
        return "code"
    return "planner"
