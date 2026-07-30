"""Regression test for a real crash found via manual testing: the browser's
React StrictMode double-connects in dev mode, and if a client disconnects
mid-run, the backend used to crash trying to report an error back over the
now-dead socket. This test simulates exactly that (close the client mid-
stream) and confirms the server survives it — a fresh connection afterward
must still work normally, proving the disconnect didn't take down the
shared event loop / crash the app.
"""
from fastapi.testclient import TestClient

from backend.main import app
from nodes.code import CodeSchema
from nodes.planner import PlanSchema, PlanSubtaskSchema
from nodes.review import ReviewSchema
from tests.test_integration import FakeLLM, scripted

PLAN = PlanSchema(subtasks=[PlanSubtaskSchema(id="c1", description="write add()", type="code")])
CODE = CodeSchema(code="def add(a, b):\n    return a + b\n", tests=(
    "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
))
REVIEW = ReviewSchema(feedback="looks good")


def _patch_fast_graph(monkeypatch, runs: int = 1):
    # A server-side graph run can outlive a client that has already
    # disconnected (the server only notices on its next send/receive), so
    # tests simulating a disconnect need enough scripted responses to cover
    # that abandoned run *plus* whatever runs after it, not just one.
    monkeypatch.setattr("nodes.planner.get_llm", scripted([FakeLLM(structured_response=PLAN)] * runs))
    monkeypatch.setattr("nodes.code.get_llm", scripted([FakeLLM(structured_response=CODE)] * runs))
    monkeypatch.setattr("nodes.review.get_llm", scripted([FakeLLM(structured_response=REVIEW)] * runs))
    monkeypatch.setattr(
        "nodes.synthesizer.get_llm",
        scripted([FakeLLM(text_content="# Report\n\nDone.")] * runs),
    )


def test_normal_run_completes(monkeypatch):
    _patch_fast_graph(monkeypatch)
    with TestClient(app) as client, client.websocket_connect("/ws/run") as ws:
        ws.send_json({"task": "implement add()"})
        events = []
        while True:
            event = ws.receive_json()
            events.append(event)
            if event["type"] in ("done", "error"):
                break
        assert events[-1]["type"] == "done"
        assert any(e.get("node") == "code" for e in events if e["type"] == "node_update")


def test_server_survives_client_disconnecting_mid_run(monkeypatch):
    _patch_fast_graph(monkeypatch, runs=2)
    with TestClient(app) as client:
        # Open a connection, send a task, then abandon it immediately without
        # reading any events — simulates StrictMode's rapid open-then-close
        # and/or a page reload/tab close mid-run.
        with client.websocket_connect("/ws/run") as ws:
            ws.send_json({"task": "implement add()"})
        # Exiting the `with` block above closes the client side immediately.

        # The real assertion: the server must still be healthy afterward —
        # a fresh connection works exactly as if nothing happened.
        with client.websocket_connect("/ws/run") as ws2:
            ws2.send_json({"task": "implement add()"})
            events = []
            while True:
                event = ws2.receive_json()
                events.append(event)
                if event["type"] in ("done", "error"):
                    break
            assert events[-1]["type"] == "done"


def test_health_endpoint_survives_after_disconnect(monkeypatch):
    _patch_fast_graph(monkeypatch)
    with TestClient(app) as client:
        with client.websocket_connect("/ws/run") as ws:
            ws.send_json({"task": "implement add()"})
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}
