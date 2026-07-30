"""FastAPI backend: a single WebSocket endpoint that runs the LangGraph agent
and streams its node events live to the browser. Reuses graph.py, nodes/*,
sandbox.py, etc. exactly as-is — this is purely a new interface on the same
graph the CLI drives, not a reimplementation.

Local-only by design: the graph executes LLM-generated code (sandbox.py), so
this is meant to be run on localhost, not deployed publicly. No deploy config
is provided for this backend, on purpose.
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from cli import initial_state
from graph import build_graph

app = FastAPI(title="LangGraph Supervisor UI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.websocket("/ws/run")
async def run_ws(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            payload = await websocket.receive_json()
            task = (payload.get("task") or "").strip()
            if not task:
                continue

            graph = build_graph()
            try:
                async for event in graph.astream(initial_state(task), stream_mode="updates"):
                    for node_name, update in event.items():
                        await websocket.send_json({
                            "type": "node_update",
                            "node": node_name,
                            "data": update or {},
                        })
                await websocket.send_json({"type": "done"})
            except WebSocketDisconnect:
                # The client is gone (tab closed, page reloaded, dev-mode
                # double-connect, network blip) — there's no one to report an
                # error to. Re-raise so the outer handler exits cleanly
                # instead of trying (and failing) to send on a dead socket.
                raise
            except Exception as e:
                # A real failure (bad LLM response, sandbox error, etc.), as
                # opposed to a disconnect — the client is still there, so try
                # to tell it. But that send itself can race a disconnect, so
                # it must not be allowed to raise an unhandled exception here.
                try:
                    await websocket.send_json({"type": "error", "message": str(e)})
                except WebSocketDisconnect:
                    raise
                except Exception:
                    pass
    except WebSocketDisconnect:
        pass
