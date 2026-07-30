"""Full-graph integration test: only the LLM calls are faked (scripted,
per-node), the sandbox execution is real. This is what actually proves the
fail -> retry -> pass cycle works, not just that the routing functions are
individually correct.
"""
from types import SimpleNamespace

from graph import build_graph
from nodes.code import CodeSchema
from nodes.planner import PlanSchema, PlanSubtaskSchema
from nodes.review import ReviewSchema
from state import AgentState

BUGGY_CODE = "def add(a, b):\n    return a - b\n"  # bug: subtracts
FIXED_CODE = "def add(a, b):\n    return a + b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"


class FakeLLM:
    """Mimics the minimal ChatOpenAI interface the nodes use: plain .invoke()
    for free text, and .with_structured_output(Schema).invoke() for structured."""

    def __init__(self, structured_response=None, text_content=None):
        self._structured_response = structured_response
        self._text_content = text_content

    def invoke(self, messages):
        return SimpleNamespace(content=self._text_content)

    def with_structured_output(self, schema):
        return SimpleNamespace(invoke=lambda messages: self._structured_response)


def scripted(fakes):
    it = iter(fakes)

    def _get_llm(temperature: float = 0.2):
        return next(it)

    return _get_llm


def initial_state() -> AgentState:
    return AgentState(
        task="Implement and test an add() function.",
        plan=[],
        research_notes=[],
        code="",
        tests="",
        review_verdict=None,
        review_feedback="",
        iteration=0,
        max_iterations=3,
        final_report="",
    )


def test_full_graph_research_then_code_fail_retry_pass(monkeypatch):
    plan = PlanSchema(subtasks=[
        PlanSubtaskSchema(id="r1", description="Research add() conventions", type="research"),
        PlanSubtaskSchema(id="c1", description="Implement add()", type="code"),
    ])

    monkeypatch.setattr("nodes.planner.get_llm", scripted([FakeLLM(structured_response=plan)]))

    monkeypatch.setattr("nodes.research.search_web", lambda query, max_results=5: "canned search results")
    monkeypatch.setattr(
        "nodes.research.get_llm", scripted([FakeLLM(text_content="Addition is commutative.")])
    )

    monkeypatch.setattr("nodes.code.get_llm", scripted([
        FakeLLM(structured_response=CodeSchema(code=BUGGY_CODE, tests=TESTS)),
        FakeLLM(structured_response=CodeSchema(code=FIXED_CODE, tests=TESTS)),
    ]))

    monkeypatch.setattr("nodes.review.get_llm", scripted([
        FakeLLM(structured_response=ReviewSchema(feedback="Looks like a sign error.")),
        FakeLLM(structured_response=ReviewSchema(feedback="Looks correct now.")),
    ]))

    monkeypatch.setattr(
        "nodes.synthesizer.get_llm", scripted([FakeLLM(text_content="# Final Report\n\nDone.")])
    )

    app = build_graph()
    events = list(app.stream(initial_state(), stream_mode="updates"))

    node_sequence = [name for event in events for name in event]
    assert node_sequence.count("code") == 2
    assert node_sequence.count("review") == 2

    review_verdicts = [
        event["review"]["review_verdict"] for event in events if "review" in event
    ]
    assert review_verdicts == ["fail", "pass"]

    research_events = [event["research"] for event in events if "research" in event]
    assert len(research_events) == 1
    assert "Addition is commutative." in research_events[0]["research_notes"][0]

    final_events = [event["synthesizer"] for event in events if "synthesizer" in event]
    assert len(final_events) == 1
    report = final_events[0]["final_report"]
    assert "# Final Report\n\nDone." in report  # LLM-authored prose, passed through
    assert FIXED_CODE in report  # verified code spliced in verbatim, not re-transcribed
    assert "✅ Tests passed." in report
