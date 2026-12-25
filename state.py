import operator
from typing import Annotated, Literal, NotRequired, TypedDict


class Subtask(TypedDict):
    id: str
    description: str
    type: Literal["research", "code"]
    status: Literal["pending", "done"]


class AgentState(TypedDict):
    task: str
    plan: list[Subtask]
    research_notes: Annotated[list[str], operator.add]
    code: str
    tests: str
    review_verdict: Literal["pass", "fail"] | None
    review_feedback: str
    iteration: int
    max_iterations: int
    final_report: str
    # Last code/tests that actually passed the sandbox. A later subtask that
    # extends the solution can fail; this keeps the verified version around.
    best_code: NotRequired[str]
    best_tests: NotRequired[str]
