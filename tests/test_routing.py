from routing import next_pending_subtask, route_after_planner, route_after_review


def _state(**overrides):
    base = {
        "task": "demo",
        "plan": [],
        "research_notes": [],
        "code": "",
        "tests": "",
        "review_verdict": None,
        "review_feedback": "",
        "iteration": 0,
        "max_iterations": 3,
        "final_report": "",
    }
    base.update(overrides)
    return base


def _subtask(id_, type_, status="pending"):
    return {"id": id_, "description": f"do {id_}", "type": type_, "status": status}


def test_next_pending_subtask_returns_first_pending():
    state = _state(plan=[_subtask("a", "research", "done"), _subtask("b", "code", "pending")])
    assert next_pending_subtask(state)["id"] == "b"


def test_next_pending_subtask_returns_none_when_all_done():
    state = _state(plan=[_subtask("a", "research", "done"), _subtask("b", "code", "done")])
    assert next_pending_subtask(state) is None


def test_route_after_planner_empty_plan_goes_to_synthesizer():
    assert route_after_planner(_state(plan=[])) == "synthesizer"


def test_route_after_planner_routes_to_pending_subtask_type():
    state = _state(plan=[_subtask("a", "research")])
    assert route_after_planner(state) == "research"

    state = _state(plan=[_subtask("a", "code")])
    assert route_after_planner(state) == "code"


def test_route_after_planner_all_done_goes_to_synthesizer():
    state = _state(plan=[_subtask("a", "research", "done"), _subtask("b", "code", "done")])
    assert route_after_planner(state) == "synthesizer"


def test_route_after_review_retries_on_fail_within_budget():
    state = _state(review_verdict="fail", iteration=1, max_iterations=3)
    assert route_after_review(state) == "code"


def test_route_after_review_stops_retrying_at_budget():
    state = _state(review_verdict="fail", iteration=3, max_iterations=3)
    assert route_after_review(state) == "planner"


def test_route_after_review_goes_to_planner_on_pass():
    state = _state(review_verdict="pass", iteration=1, max_iterations=3)
    assert route_after_review(state) == "planner"
