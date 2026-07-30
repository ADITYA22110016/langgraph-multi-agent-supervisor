# Multi-Agent Research/Coding Supervisor (LangGraph)

A LangGraph supervisor agent that breaks a task into research and coding
subtasks, routes each to a specialist worker, and — when generated code
fails its own tests — cycles back and retries instead of giving up. The
point of this project is LangGraph's actual differentiators over a plain
LangChain chain: conditional routing, shared mutable state, and real cycles.

```
python cli.py "Research how to correctly merge overlapping intervals \
(including touching intervals like [1,3] and [3,5]) and implement + \
thoroughly test a merge_intervals function."
```

![CLI trace: planner creates a plan, research worker searches the web, code worker writes a solution, review executes it in a sandbox and passes, synthesizer produces a final report](assets/demo.svg)

There's also a local-only web UI (FastAPI + React + Three.js) that streams the
same graph live and visualizes the actual node topology as it executes:

![Web UI: a 3D graph of the 5 nodes (Planner, Research, Code, Review, Report) with a live trace panel and rendered final report](assets/ui_demo.png)

## Architecture

```mermaid
flowchart TD
    START((start)) --> planner
    planner -- "plan empty: create plan" --> planner
    planner -- "next subtask is research" --> research[research_worker]
    planner -- "next subtask is code" --> code[code_worker]
    planner -- "no subtasks left" --> synth[synthesizer]
    research -- "mark subtask done" --> planner
    code -- "always" --> review[review_worker]
    review -- "fail + budget left: retry" --> code
    review -- "pass, or budget exhausted" --> planner
    synth --> END((end))
```

- **`planner`** creates the subtask plan once (LLM call), then acts as a
  pass-through every time a worker returns — the actual routing decision is
  a separate, pure conditional-edge function (`routing.py`) with no LLM call,
  so it's unit-testable against hand-built state with no network dependency.
- **`research_worker`** searches the web (DuckDuckGo) and synthesizes findings
  for one subtask at a time.
- **`code_worker`** generates a Python solution + pytest tests, using
  accumulated research notes as context and prior review feedback if this is
  a retry.
- **`review_worker`** actually **executes** the code in `sandbox.py` — a
  real pass/fail from pytest, not an LLM's opinion — plus a qualitative LLM
  pass over style. A failed review routes back to `code_worker`, bounded by
  `max_iterations` so it can't loop forever.
- **`synthesizer`** produces the final report once no subtasks remain.

## Real bugs found by actually running this, not just reading the code

Every one of these was caught by executing the real graph against the real
NVIDIA API — none would have shown up from code review alone.

1. **`with_structured_output` guarantees a string field, not its content
   format.** The model sometimes wrapped the `code`/`tests` fields in a
   markdown fence (and stray filename labels like `solution.py`) despite the
   schema typing them as plain strings — Pydantic validates the type, not
   whether it's fenced. That landed as a literal `SyntaxError` in the
   sandbox. Fixed with a defensive `_strip_code_fence()` in `nodes/code.py`,
   not just stronger prompt wording (which alone didn't reliably prevent it)
   — pinned by `tests/test_code_sanitization.py`.
2. **LangGraph normalizes an empty node update to `None`, not `{}`, in
   `stream_mode="updates"`.** The planner's pass-through return (`return {}`)
   showed up as `None` in the stream, crashing the CLI's renderer on
   `update.get(...)`. Fixed in `cli.py`.
3. **Never ask an LLM to transcribe exact text — splice it in instead.** The
   synthesizer originally asked the model to include "the final code" in its
   generated report; even though the actual verified code was correct, the
   model's own reproduction of it in prose occasionally dropped a token
   (e.g. a function's arguments). The fix wasn't a better prompt — it's
   `nodes/synthesizer.py` only asking the LLM for prose, then splicing
   `state["code"]` in verbatim via string formatting. (Verified by direct
   inspection — `state["code"] in state["final_report"]` — after a visual
   read of a terminal capture initially looked like it still had the bug;
   it didn't, the terminal rendering had mangled a wrapped line. Always
   verify programmatically over trusting a rendered transcript.)
4. **A WebSocket disconnect mid-run used to crash the backend and hang the
   frontend forever.** React's `StrictMode` double-connects in dev mode, and
   any dropped connection (a reload, a network blip) triggered an unhandled
   exception in `backend/main.py` trying to report an error back over an
   already-dead socket. Worse, the frontend had no recovery path at all — a
   dropped connection mid-run just froze the UI on "Working…" indefinitely,
   with the "Run" button also disabled forever. This is what a real bug
   report ("the reviewer keeps failing, nothing renders") turned out to
   actually be. Fixed on both sides: the backend now handles disconnects
   without crashing (`tests/test_backend_ws.py` simulates one and asserts
   the server stays healthy for the next connection), and the frontend
   auto-reconnects, shows a visible connected/disconnected indicator,
   validates the connection is actually open before sending — a submit
   triggered by pressing Enter bypasses a disabled submit *button*, so that
   check has to live in the submit handler too — and arms a last-resort
   stall watchdog so a silent hang of any cause surfaces an error instead
   of hanging forever.

## Sandbox safety

`sandbox.py` executes LLM-generated code in a fresh temp directory via
`subprocess.run` with a **deliberately minimal environment** (`PATH` only —
not `os.environ.copy()`) and a hard wall-clock timeout. This is intentionally
different from how the sibling MCP project spawns its subprocess: that one
runs *our own trusted code* and needs the full environment (API keys, etc.);
this one runs *untrusted, LLM-generated code*, so secrets are kept out on
purpose.

This is process-level isolation, not a full OS sandbox — there's no network-
namespace isolation, so a sufficiently adversarial payload could still
attempt network calls. That's an accepted tradeoff for a local-only demo,
called out explicitly rather than glossed over: this project is **not
deployed publicly** for exactly this reason. Real multi-tenant or
public-facing use would need a container or gVisor-style sandbox instead.

## Getting started

```bash
git clone <your-fork-url>
cd langgraph-multi-agent-supervisor
cp .env.example .env
# edit .env and add your NVIDIA_API_KEY (free key: https://build.nvidia.com)

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python cli.py "Implement and test a function that checks if a binary tree is balanced."
```

### Web UI (optional, local-only)

A FastAPI backend streams the same graph over a WebSocket; a React + Three.js
frontend visualizes the live node topology. Same reasoning as `sandbox.py`
above: this executes LLM-generated code, so it's meant for `localhost` only —
no deploy config is provided for it, on purpose.

```bash
# terminal 1 — backend (from the repo root, same venv as above)
uvicorn backend.main:app --host 127.0.0.1 --port 8000

# terminal 2 — frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:5173, type a task, hit Run.

## Testing

```bash
pytest -q    # 20 tests: sandbox, routing, code sanitization, full-graph integration, backend WebSocket
ruff check .

cd frontend && npm run build && npm run lint   # type-check + lint the UI
```

- `tests/test_sandbox.py` — real subprocess execution: pass/fail detection,
  timeout on an infinite loop, and a self-verifying test that a fake secret
  set in the parent process's environment is genuinely absent inside the
  sandboxed code.
- `tests/test_routing.py` — the conditional-edge functions as pure functions,
  no LLM, no graph.
- `tests/test_code_sanitization.py` — regression tests for the markdown-fence
  bug described above.
- `tests/test_integration.py` — runs the **real graph** end-to-end with only
  the LLM calls faked (scripted per-node) and the **real sandbox**, proving
  the fail → retry → pass cycle actually happens, not just that the routing
  logic looks right in isolation.
- `tests/test_backend_ws.py` — simulates a client disconnecting mid-run
  against the real FastAPI app and asserts the server survives it cleanly;
  regression coverage for bug #4 above.

## Project structure

```
langgraph-multi-agent-supervisor/
├── cli.py                 # CLI entrypoint, rich trace rendering
├── graph.py                # StateGraph wiring (nodes + conditional edges)
├── state.py                  # AgentState TypedDict
├── routing.py                  # pure conditional-edge functions (no LLM)
├── sandbox.py                    # isolated code execution
├── llm.py                          # ChatOpenAI factory (NVIDIA NIM endpoint)
├── config.py                        # pydantic-settings
├── nodes/
│   ├── planner.py                     # plan creation (LLM, structured output)
│   ├── research.py                      # web search + synthesis
│   ├── code.py                            # code generation + fence sanitization
│   ├── review.py                            # sandbox execution + qualitative review
│   └── synthesizer.py                         # final report (prose + spliced code)
├── backend/                # local-only web UI backend
│   └── main.py                # FastAPI + WebSocket, reuses graph.py as-is
├── frontend/                # React + Vite + TS + Three.js UI
│   └── src/
│       ├── App.tsx
│       ├── components/{GraphView,TaskInput,TracePanel,FinalReport}.tsx
│       ├── hooks/useRunSocket.ts   # WS connection, reconnect, stall watchdog
│       └── store/useAppStore.ts
├── tests/
└── .github/workflows/ci.yml
```

## Known limitations

- Local-only by design (see Sandbox safety above) — no live deployment.
- Sandbox isolation is process-level (temp dir, minimal env, timeout), not a
  full OS/container sandbox.
- The research worker uses free DuckDuckGo search with no API key, so result
  quality varies — this is a portfolio/demo project, not a production
  research tool.
- A single agent run makes several sequential LLM calls (research, code,
  review, possibly retries, synthesis); under real API latency variance a run
  can take a couple of minutes. The stall watchdog gives up after 3 minutes
  of total silence, not per-call.

## License

MIT — see [LICENSE](LICENSE).
