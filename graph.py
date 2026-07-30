"""Builds the LangGraph StateGraph: planner routes to research/code workers,
code always goes through review, and a failed review cycles back to code
(bounded by max_iterations) instead of proceeding — the core supervisor +
cyclic-retry pattern this project exists to demonstrate.
"""
from langgraph.graph import END, START, StateGraph

from nodes.code import code_node
from nodes.planner import planner_node
from nodes.research import research_node
from nodes.review import review_node
from nodes.synthesizer import synthesizer_node
from routing import route_after_planner, route_after_review
from state import AgentState


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_node)
    graph.add_node("research", research_node)
    graph.add_node("code", code_node)
    graph.add_node("review", review_node)
    graph.add_node("synthesizer", synthesizer_node)

    graph.add_edge(START, "planner")
    graph.add_conditional_edges(
        "planner", route_after_planner,
        {"research": "research", "code": "code", "synthesizer": "synthesizer"},
    )
    graph.add_edge("research", "planner")
    graph.add_edge("code", "review")
    graph.add_conditional_edges(
        "review", route_after_review,
        {"code": "code", "planner": "planner"},
    )
    graph.add_edge("synthesizer", END)

    return graph.compile()
