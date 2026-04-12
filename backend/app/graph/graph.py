import logging
from langgraph.graph import StateGraph, END, START

from app.graph.state import AgentState
from app.graph.nodes import (
    planner_node, executor_node, critic_node,
    guardrail_node, output_node
)


def route_after_critic(state: AgentState) -> str:
    """
    Conditional edge - the heart of self-correction.
    
    Decides:
    - If PASS → proceed to guardrail
    - If REVISE_* and attempts < 3 → loop back to executor
    - If REVISE_* and attempts >= 3 → force proceed to guardrail
    """
    verdict = state.get("critic_verdict", "PASS")
    attempt = state.get("attempt_number", 1)
    max_attempts = 3
    
    logging.info(f"[Router] Verdict: {verdict} | Attempt: {attempt}/{max_attempts}")
    
    # PASS → proceed to guardrail
    if verdict == "PASS":
        logging.info(f"[Router] PASS → proceeding to guardrail")
        return "guardrail"
    
    # REVISE and under max attempts → loop back
    if attempt < max_attempts:
        logging.info(f"[Router] {verdict} → looping back to executor (attempt {attempt}/{max_attempts})")
        return "executor"
    
    # Max attempts reached → force proceed
    logging.info(f"[Router] Max attempts reached → forcing to guardrail")
    return "guardrail"


def build_graph():
    """
    Build and compile the LangGraph with self-correction loop.
    
    Flow:
    START → planner → executor → critic → [conditional]
                                              ├─ PASS → guardrail → output → END
                                              └─ REVISE → executor (loop back)
    """
    
    # Create graph with our state schema
    graph = StateGraph(AgentState)
    
    # ============================================================
    # ADD NODES
    # ============================================================
    graph.add_node("planner", planner_node)
    graph.add_node("executor", executor_node)
    graph.add_node("critic", critic_node)
    graph.add_node("guardrail", guardrail_node)
    graph.add_node("output", output_node)
    
    # ============================================================
    # ADD EDGES
    # ============================================================
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "executor")
    graph.add_edge("executor", "critic")
    graph.add_edge("guardrail", "output")
    graph.add_edge("output", END)
    
    # ============================================================
    # CONDITIONAL EDGE (The Self-Correction Loop)
    # ============================================================
    graph.add_conditional_edges(
        "critic",
        route_after_critic,
        {
            "executor": "executor",    # Loop back for revision
            "guardrail": "guardrail"    # Proceed to output
        }
    )
    
    # Compile the graph
    compiled_graph = graph.compile()
    
    logging.info("LangGraph compiled with self-correction loop")
    
    return compiled_graph


def run_graph(initial_state: AgentState):
    """Run the graph with initial state and return final state"""
    graph = build_graph()
    final_state = graph.invoke(initial_state)
    return final_state