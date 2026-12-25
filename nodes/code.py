"""Code worker: generates a Python solution + pytest tests for the current
pending code subtask, using accumulated research notes as context, and prior
review feedback if this is a retry after a failed review."""
import re

from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from llm import get_llm
from routing import next_pending_subtask
from state import AgentState

CODE_PROMPT = """You are a careful Python engineer. Write a solution for this subtask, \
plus a pytest test file that verifies it.

Subtask: {subtask}

Relevant research notes (if any):
{research_notes}
{feedback_section}
Requirements:
- `code` must be a complete, self-contained Python module (standard library only).
- `tests` must import from `solution` (e.g. `from solution import my_function`) and use \
plain pytest-style `def test_...():` functions with `assert`.
- Both fields must contain ONLY raw Python source — no markdown code fences, no \
filename labels, no surrounding prose.
"""

_FENCE_RE = re.compile(r"```(?:python)?\s*\n?(.*?)\n?```", re.DOTALL)


def _strip_code_fence(text: str) -> str:
    """Structured output only guarantees the field is a *string* — the model
    sometimes wraps it in a markdown fence (and stray filename labels) anyway,
    which would otherwise land as a literal SyntaxError in the sandbox. Prompt
    wording alone didn't reliably prevent this (observed in manual testing),
    so this is a programmatic cleanup, not just a stronger ask."""
    text = text.strip()
    match = _FENCE_RE.search(text)
    if match:
        return match.group(1).strip()
    return text

BASELINE_TEMPLATE = """
An earlier step already produced this code and these tests, and they PASS in the sandbox.
Extend this solution for the new subtask instead of starting over. Keep the existing
passing tests (fix a test only if it contradicts the subtask), and add new ones.

Current code:
{code}

Current tests:
{tests}
"""

FEEDBACK_TEMPLATE = """
The previous attempt failed review. Feedback to address:
{feedback}
"""


class CodeSchema(BaseModel):
    code: str
    tests: str


def code_node(state: AgentState) -> dict:
    subtask = next_pending_subtask(state)
    assert subtask is not None and subtask["type"] == "code"

    feedback_section = ""
    if state.get("review_feedback"):
        feedback_section = FEEDBACK_TEMPLATE.format(feedback=state["review_feedback"])
    elif state.get("best_code"):
        feedback_section = BASELINE_TEMPLATE.format(code=state["best_code"], tests=state.get("best_tests", ""))

    llm = get_llm()
    structured = llm.with_structured_output(CodeSchema)
    result: CodeSchema = structured.invoke([
        HumanMessage(content=CODE_PROMPT.format(
            subtask=subtask["description"],
            research_notes="\n".join(state.get("research_notes", [])) or "(none)",
            feedback_section=feedback_section,
        ))
    ])

    return {"code": _strip_code_fence(result.code), "tests": _strip_code_fence(result.tests)}
