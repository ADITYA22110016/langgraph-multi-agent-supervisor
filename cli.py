"""CLI entrypoint.

Usage:
    python cli.py "<task description>"
"""
import sys

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

from graph import build_graph
from state import AgentState

console = Console()


def initial_state(task: str, max_iterations: int = 3) -> AgentState:
    return AgentState(
        task=task,
        plan=[],
        research_notes=[],
        code="",
        tests="",
        review_verdict=None,
        review_feedback="",
        iteration=0,
        max_iterations=max_iterations,
        final_report="",
    )


def render_event(node_name: str, update: dict | None) -> None:
    if update is None:
        # LangGraph normalizes a node's empty-dict update (a pure pass-through,
        # e.g. the planner routing without creating a new plan) to None in the
        # "updates" stream — nothing to render.
        return
    if node_name == "planner" and update.get("plan"):
        lines = "\n".join(f"  [{s['type']}] {s['description']}" for s in update["plan"])
        console.print(Panel(lines, title="[bold cyan]Planner: created plan[/]"))
    elif node_name == "research":
        note = (update.get("research_notes") or [""])[-1]
        console.print(Panel(note, title="[bold green]Research worker[/]"))
    elif node_name == "code":
        console.print(Panel(Syntax(update.get("code", ""), "python"), title="[bold yellow]Code worker[/]"))
    elif node_name == "review":
        verdict = update.get("review_verdict")
        color = "green" if verdict == "pass" else "red"
        console.print(Panel(update.get("review_feedback", ""), title=f"[bold {color}]Review: {verdict}[/]"))
    elif node_name == "synthesizer":
        console.print(Panel(update.get("final_report", ""), title="[bold magenta]Final report[/]"))


def main() -> None:
    if len(sys.argv) < 2:
        print('Usage: python cli.py "<task description>"')
        raise SystemExit(1)
    task = " ".join(sys.argv[1:])

    console.print(Panel(task, title="[bold]Task[/]"))

    app = build_graph()
    for event in app.stream(initial_state(task), stream_mode="updates"):
        for node_name, update in event.items():
            render_event(node_name, update)


if __name__ == "__main__":
    main()
