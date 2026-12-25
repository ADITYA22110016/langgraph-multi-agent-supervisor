"""Planner node: creates the initial subtask plan once, then acts as a
pass-through — every worker returns control here, and the route_after_planner
conditional edge (routing.py) decides what happens next based on state alone.
"""
from typing import Literal

from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from llm import get_llm
from state import AgentState, Subtask

PLANNER_PROMPT = """You are a planning agent. Break the user's task into a short, \
focused sequence of 2-4 subtasks, each tagged as "research" (gather information) or \
"code" (write and test a Python implementation). Research subtasks should come before \
the code subtasks that depend on them. Keep it tight — most tasks only need one \
research subtask and one code subtask.

Task: {task}
"""


class PlanSubtaskSchema(BaseModel):
    id: str
    description: str
    type: Literal["research", "code"]


class PlanSchema(BaseModel):
    subtasks: list[PlanSubtaskSchema]


def create_plan(task: str) -> list[Subtask]:
    llm = get_llm()
    structured = llm.with_structured_output(PlanSchema)
    result: PlanSchema = structured.invoke([HumanMessage(content=PLANNER_PROMPT.format(task=task))])
    return [
        Subtask(id=s.id, description=s.description, type=s.type, status="pending")
        for s in result.subtasks
    ]


def planner_node(state: AgentState) -> dict:
    if not state["plan"]:
        return {"plan": create_plan(state["task"])}
    # Control only comes back here once a subtask is finished, so start the
    # next one clean: its own retry budget, and no review feedback from the
    # previous subtask (which used to be shown to the code worker as if its
    # fresh attempt had already failed).
    return {"iteration": 0, "review_feedback": ""}
