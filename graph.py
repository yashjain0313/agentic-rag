from collections.abc import Callable

from state import GraphState

from langgraph.graph import StateGraph, START, END

from nodes import (
    route_question,
    retrieve_documents,
    grade_documents,
    search_web,
    rewrite_query,
    generate_answer,
    direct_answer,
    insufficient_context
)

builder = StateGraph(GraphState)


def log_node(name: str, node: Callable[[GraphState], dict]) -> Callable[[GraphState], dict]:
    def logged_node(state: GraphState) -> dict:
        flow_id = state.get("flow_id", "untracked")
        label = "retrieve (knowledge_base)" if name == "retrieve" else name
        print(f"[flow {flow_id}] node={label}", flush=True)

        result = node(state)
        if name == "router":
            print(f"[flow {flow_id}] route={result['route']}", flush=True)
        return result

    return logged_node


# Register all nodes
builder.add_node("router", log_node("router", route_question))
builder.add_node("retrieve", log_node("retrieve", retrieve_documents))
builder.add_node("grade", log_node("grade", grade_documents))
builder.add_node("web_search", log_node("web_search", search_web))
builder.add_node("rewrite", log_node("rewrite", rewrite_query))
builder.add_node("generate", log_node("generate", generate_answer))
builder.add_node("direct_answer", log_node("direct_answer", direct_answer))
builder.add_node("fallback", log_node("fallback", insufficient_context))

def decide_route(state: GraphState) -> str:

    if state["route"] == "knowledge_base":
        return "retrieve"

    return "direct_answer"


def decide_after_grading(state: GraphState) -> str:

    # Sufficient context
    if state["relevant"]:
        return "generate"

    # Knowledge base failed
    if state["source"] == "knowledge_base":
        return "web_search"

    # Web search failed, but retry is available
    if state.get("retry_count", 0) < 1:
        return "rewrite"

    # All attempts exhausted
    return "fallback"


# Entry point
builder.add_edge(START, "router")

# Router decision
builder.add_conditional_edges(
    "router",
    decide_route,
    {
        "retrieve": "retrieve",
        "direct_answer": "direct_answer"
    }
)

# Grade retrieved documents
builder.add_edge("retrieve", "grade")

# Decision after grading
builder.add_conditional_edges(
    "grade",
    decide_after_grading,
    {
        "generate": "generate",
        "web_search": "web_search",
        "rewrite": "rewrite",
        "fallback": "fallback"
    }
)

# Grade web search results
builder.add_edge("web_search", "grade")

# Retry retrieval with rewritten query
builder.add_edge("rewrite", "retrieve")

# Terminal nodes
builder.add_edge("generate", END)
builder.add_edge("direct_answer", END)
builder.add_edge("fallback", END)

graph = builder.compile()


if __name__ == "__main__":

    image = graph.get_graph().draw_mermaid_png()

    with open("workflow.png", "wb") as file:
        file.write(image)