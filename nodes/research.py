"""Research worker: searches the web for the current pending research subtask
and synthesizes findings via the LLM."""
from langchain_core.messages import HumanMessage

from llm import get_llm
from routing import next_pending_subtask
from state import AgentState

SYNTHESIS_PROMPT = """Summarize the following web search results into 3-6 concise, \
factual bullet points relevant to this research question. Don't invent anything beyond \
what's in the results — if they don't answer the question, say so plainly.

Research question: {question}

Search results:
{results}
"""


def search_web(query: str, max_results: int = 5) -> str:
    from ddgs import DDGS

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
    except Exception as e:
        return f"Search failed: {e}"

    if not results:
        return "No results found."
    return "\n".join(f"- {r.get('title', '')}: {r.get('body', '')}" for r in results)


def research_node(state: AgentState) -> dict:
    subtask = next_pending_subtask(state)
    assert subtask is not None and subtask["type"] == "research"

    raw_results = search_web(subtask["description"])

    llm = get_llm()
    synthesis = llm.invoke(
        [HumanMessage(content=SYNTHESIS_PROMPT.format(question=subtask["description"], results=raw_results))]
    )

    updated_plan = [
        {**s, "status": "done"} if s["id"] == subtask["id"] else s for s in state["plan"]
    ]
    note = f"[{subtask['description']}]\n{synthesis.content}"
    return {"plan": updated_plan, "research_notes": [note]}
