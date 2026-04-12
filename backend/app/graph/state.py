from typing import TypedDict, List, Dict, Any, Optional


class AgentState(TypedDict):
    """
    State that flows through the LangGraph.
    Every node reads from and writes to this state.
    """
    
    # ============================================================
    # INPUT
    # ============================================================
    objective: str                    # User's business question
    user_id: str                      # For episodic memory
    conversation_id: str              # For tracking conversation
    
    # ============================================================
    # PLANNING (from PlannerAgent)
    # ============================================================
    plan: Dict[str, Any]              # Execution plan with steps
    plan_steps: List[Dict]            # Individual steps to execute
    
    # ============================================================
    # RESEARCH (from Market_Search)
    # ============================================================
    market_data: List[Dict]           # Findings from web + RAG
    
    # ============================================================
    # ANALYSIS (from Financial_Analyzer)
    # ============================================================
    financial_data: Dict[str, Any]    # ROI, NPV for each country
    
    # ============================================================
    # SYNTHESIS (from Executor)
    # ============================================================
    raw_report: str                   # Initial research report
    
    # ============================================================
    # REVIEW (from CriticAgent)
    # ============================================================
    critic_score: float               # 0-100 quality score
    critic_verdict: str               # PASS, REVISE_RESEARCH, REVISE_CALCULATION
    critic_feedback: str              # Why it passed/failed
    attempt_number: int               # Current attempt (max 3)
    
    # ============================================================
    # MEMORY (loaded before planning)
    # ============================================================
    user_preferences: Dict[str, Any]  # Carbon threshold, ROI target, etc.
    
    # ============================================================
    # OUTPUT (from Guardrail + Output nodes)
    # ============================================================
    final_report: Dict[str, Any]      # Pydantic-validated JSON
    sanitized_content: str            # After guardrail scanning
    disclaimer_added: bool            # Whether disclaimer was injected
    
    # ============================================================
    # OBSERVABILITY
    # ============================================================
    errors: List[str]                 # Any errors encountered
    acp_messages: List[Dict]          # ACP audit trail