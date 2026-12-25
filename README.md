# Multi-Agent Research & Coding Supervisor

[![CI](https://github.com/ADITYA22110016/langgraph-multi-agent-supervisor/actions/workflows/ci.yml/badge.svg)](https://github.com/ADITYA22110016/langgraph-multi-agent-supervisor/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

Give it a programming task. A LangGraph supervisor splits it into research and coding subtasks, sends each to a specialist agent, **runs the generated code against its own tests in a sandbox**, and loops back to fix it when the tests fail. You get a report with code that has actually been executed, not code that merely looks right.

![Demo: the planner makes a plan, the research worker searches the web, the code worker writes merge_intervals with tests, the reviewer runs them in the sandbox (11 passed) and the report is produced](assets/demo.gif)

*Real run on 25 Dec 2026 with Nemotron 3.5 Lightning: plan, web research, code, 11 sandboxed tests passing, final report, in about 30 seconds.*

```bash
python cli.py "Implement and test merge_intervals(intervals), treating touching intervals like [1,3] and [3,5] as overlapping."
```

## How it works

```mermaid
flowchart TD
    START((start)) --> planner
    planner -- next subtask is research --> research[research_worker]
    planner -- next subtask is code --> code[code_worker]
    planner -- nothing left --> synth[synthesizer]
    research --> planner
    code --> review[review_worker]
    review -- tests fail and retries left --> code
    review -- tests pass or out of retries --> planner
    synth --> END((end))
```

- **planner** writes the plan once (2-4 subtasks), then just hands control back. The routing itself is a pure function in `routing.py` with no LLM call, so it is unit-tested against hand-built state.
- **research_worker** searches the web (via the `ddgs` metasearch library) and summarises what it finds for the current subtask.
- **code_worker** writes a solution plus pytest tests, using the research notes and, on a retry, the reviewer's feedback.
- **review_worker** executes the code in `sandbox.py`. The pass/fail comes from pytest, not from the model's opinion; the LLM only adds style notes.
- **synthesizer** writes the summary. The verified code is pasted in verbatim, never re-typed by the model.

## Sandbox

`sandbox.py` runs generated code in a fresh temp directory with a minimal environment (`PATH` only, so API keys never reach it) and a hard timeout. That is process isolation, not a container: there is no network namespace. That's why the project is local-only and has no deploy config. A public version would need a container or gVisor-style sandbox.

## Bugs found by running it

Each of these came from real runs against the NVIDIA API:

1. **A later failure threw away a working solution.** In one run the first code subtask passed all 6 tests; the second subtask rewrote both code and tests, wrote a wrong fixture, never passed, and the report showed the broken version. Now the last version that passed the sandbox is kept (`best_code` / `best_tests`) and reported if a later attempt fails, the next code subtask is told to build on the passing code, and each subtask gets its own retry budget (it used to share one counter, so later subtasks got fewer retries). Pinned by `test_later_failure_does_not_throw_away_a_passing_solution`.
2. **Stale feedback leaked into the next subtask.** The reviewer's notes from subtask 1 were shown to the code worker on subtask 2 as if its fresh attempt had already failed. Cleared when a subtask finishes.
3. **Search errors became "research".** When the search engine was unreachable, the LLM summarised the error message into research notes. Now a failed search is recorded plainly and no LLM call is spent on it.
4. **Structured output guarantees a string, not clean code.** The model sometimes wrapped `code` in a markdown fence, which landed in the sandbox as a `SyntaxError`. `_strip_code_fence()` handles it; `tests/test_code_sanitization.py` pins it.
5. **Don't ask a model to transcribe code.** The synthesizer used to include the final code in its own prose and occasionally dropped a token. Now it only writes prose and the code is spliced in.
6. **A dropped WebSocket crashed the backend and froze the UI.** The backend now survives disconnects (`tests/test_backend_ws.py`), and the frontend reconnects, shows connection state and has a stall watchdog.
7. **Model retired.** `nemotron-3-nano-30b-a3b` returns HTTP 410 since 1 Sep 2026; moved to Nemotron 3.5 Lightning with reasoning off by default (`NEMOTRON_REASONING=false`), because reasoning tokens count against the output budget.
8. **Graph labels drifted away from their nodes** on wide screens (they were CSS percentages over a 3D canvas). They're now anchored to the 3D positions.

## Run it

```bash
git clone https://github.com/ADITYA22110016/langgraph-multi-agent-supervisor.git
cd langgraph-multi-agent-supervisor
cp .env.example .env            # add NVIDIA_API_KEY (free at https://build.nvidia.com)
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python cli.py "Implement and test a function that checks if a binary tree is balanced."
```

Web UI (local only, same reasoning as the sandbox):

```bash
uvicorn backend.main:app --host 127.0.0.1 --port 8000
cd frontend && npm install && npm run dev       # http://localhost:5173
```

## Tests

```bash
pytest -q        # 21 tests
ruff check .
```

- `test_sandbox.py`: real subprocess runs: pass/fail, timeout on an infinite loop, and a check that a secret set in the parent environment is absent inside the sandbox.
- `test_routing.py`: the conditional edges as pure functions.
- `test_integration.py`: the real graph and real sandbox with only the LLM scripted, covering fail, retry, pass and the keep-the-passing-version case.
- `test_code_sanitization.py`, `test_backend_ws.py`: regression tests for bugs 4 and 6.

## Layout

```
graph.py, routing.py, state.py   the LangGraph wiring and pure routing
nodes/                           planner, research, code, review, synthesizer
sandbox.py                       isolated execution of generated code
cli.py                           terminal runner with a live trace
backend/, frontend/              local web UI (FastAPI + React + Three.js)
tests/                           pytest suite
```

## Limitations

- Local only; process-level sandbox.
- Free metasearch without an API key, so research quality and availability vary.
- One run makes several sequential LLM calls; with slow API responses a run can take a couple of minutes.

## License

MIT
