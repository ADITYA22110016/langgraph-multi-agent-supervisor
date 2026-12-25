"""Review worker: actually executes the generated code+tests in sandbox.py,
then asks the LLM for a qualitative pass over style/robustness. The sandbox's
real pass/fail is authoritative — the LLM's opinion only adds feedback text,
it cannot override a sandbox failure into a pass.
"""
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from llm import get_llm
from routing import next_pending_subtask
from sandbox import run_code_with_tests
from state import AgentState

QUALITATIVE_PROMPT = """Review this Python code for style, robustness, and obvious bugs \
the tests might have missed. The tests already {test_outcome}. Give 1-3 sentences of \
feedback — if the tests passed and the code looks reasonable, just confirm briefly.

Code:
{code}

Test output:
{test_output}
"""


class ReviewSchema(BaseModel):
    feedback: str


def review_node(state: AgentState) -> dict:
    result = run_code_with_tests(state["code"], state["tests"])
    test_outcome = "passed" if result.passed else "failed"
    test_output = (result.stdout + "\n" + result.stderr).strip() or "(no output)"

    llm = get_llm()
    structured = llm.with_structured_output(ReviewSchema)
    qualitative: ReviewSchema = structured.invoke([
        HumanMessage(content=QUALITATIVE_PROMPT.format(
            test_outcome=test_outcome, code=state["code"], test_output=test_output,
        ))
    ])

    verdict = "pass" if result.passed else "fail"
    feedback = f"Sandbox tests {test_outcome}.\n{test_output}\n\nReviewer notes: {qualitative.feedback}"
    new_iteration = state["iteration"] + 1

    updates: dict = {
        "review_verdict": verdict,
        "review_feedback": feedback,
        "iteration": new_iteration,
    }
    if result.passed:
        updates["best_code"] = state["code"]
        updates["best_tests"] = state["tests"]

    will_retry = verdict == "fail" and new_iteration < state["max_iterations"]
    if not will_retry:
        subtask = next_pending_subtask(state)
        if subtask is not None:
            updates["plan"] = [
                {**s, "status": "done"} if s["id"] == subtask["id"] else s for s in state["plan"]
            ]

    return updates
