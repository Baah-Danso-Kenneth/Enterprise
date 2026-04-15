import logging
import uuid
from typing import Dict, Any, Optional
from pathlib import Path

from app.config import config
from app.graph.state import AgentState
from app.graph.graph import run_graph
from app.graph.nodes import set_agents, set_guardrail
from app.memory.semantic import SemanticMemory
from app.memory.episodic import EpisodicMemory
from app.memory.procedural import ProceduralMemory
from app.agents.planner import PlannerAgent
from app.agents.executor import ExecutorAgent
from app.agents.critic import CriticAgent
from app.tools.guardrail import GuardrailServer


class AgentService:
    """
    Main service that orchestrates the entire agent system.
    Initializes all components and runs the LangGraph.
    """
    
    def __init__(self):
        logging.info("=" * 60)
        logging.info("Initializing Enterprise Strategy Architect")
        logging.info("=" * 60)
        
        # ============================================================
        # 1. LOAD DATA FOR SEMANTIC MEMORY
        # ============================================================
        data_path = Path(__file__).parent.parent.parent / config.DATA_PATH
        self.semantic_memory = SemanticMemory(str(data_path))
        logging.info("Semantic memory initialized (FAISS + Cohere)")
        
        # ============================================================
        # 2. INITIALIZE EPISODIC MEMORY (will be per-user at runtime)
        # ============================================================
        logging.info("✅ Episodic memory ready (per-user JSON)")
        
        # ============================================================
        # 3. INITIALIZE PROCEDURAL MEMORY
        # ============================================================
        self.procedural_memory = ProceduralMemory()
        logging.info("✅ Procedural memory loaded")
        
        # ============================================================
        # 4. INITIALIZE AGENTS
        # ============================================================
        self.planner = PlannerAgent()
        self.executor = ExecutorAgent(self.semantic_memory)
        self.critic = CriticAgent()
        logging.info("✅ A2A agents initialized (Planner, Executor, Critic)")
        
        # ============================================================
        # 5. INITIALIZE GUARDRAIL
        # ============================================================
        self.guardrail = GuardrailServer()
        logging.info("✅ Guardrail tool initialized")
        
        # ============================================================
        # 6. INJECT AGENTS INTO GRAPH NODES
        # ============================================================
        set_agents(self.planner, self.executor, self.critic)
        set_guardrail(self.guardrail)
        logging.info("✅ Agents injected into LangGraph nodes")
        
        logging.info("=" * 60)
        logging.info("Enterprise Strategy Architect Ready")
        logging.info("=" * 60)
    
    def recommend(self, objective: str, user_id: str = "default") -> Dict[str, Any]:
        """
        Process a business objective through the agent pipeline.
        
        Args:
            objective: Business question to analyze
            user_id: User identifier for episodic memory
        
        Returns:
            Dict with recommendations, score, and metadata
        """
        logging.info(f"\n{'='*60}")
        logging.info(f"New Request: {objective[:80]}...")
        logging.info(f"User: {user_id}")
        logging.info(f"{'='*60}")
        
        # Load user preferences from episodic memory
        episodic_memory = EpisodicMemory(user_id)
        user_preferences = episodic_memory.get_preferences()
        
        # Create initial state
        initial_state: AgentState = {
            # Input
            "objective": objective,
            "user_id": user_id,
            "conversation_id": str(uuid.uuid4()),
            
            # Planning (empty initially)
            "plan": {},
            "plan_steps": [],
            
            # Research (empty initially)
            "market_data": [],
            
            # Analysis (empty initially)
            "financial_data": {},
            
            # Synthesis (empty initially)
            "raw_report": "",
            
            # Review (empty initially)
            "critic_score": 0.0,
            "critic_verdict": "",
            "critic_feedback": "",
            "attempt_number": 1,
            
            # Memory
            "user_preferences": user_preferences,
            
            # Output (empty initially)
            "final_report": {},
            "sanitized_content": "",
            "disclaimer_added": False,
            
            # Observability
            "errors": [],
            "acp_messages": []
        }
        
        # Run the graph
        try:
            final_state = run_graph(initial_state)
            
            # Store session in episodic memory
            episodic_memory.add_to_history(
                objective=objective,
                verdict=final_state.get("critic_verdict", "UNKNOWN"),
                score=final_state.get("critic_score", 0),
                report=final_state.get("final_report", {}),
                attempts=final_state.get("attempt_number", 1) - 1,
                conversation_id=final_state.get("conversation_id", "")
            )
            
            # Prepare response
            response = {
                "success": True,
                "conversation_id": final_state.get("conversation_id"),
                "report": final_state.get("final_report", {}),
                "score": final_state.get("critic_score", 0),
                "verdict": final_state.get("critic_verdict", "UNKNOWN"),
                "attempts": final_state.get("attempt_number", 1) - 1,
                "feedback": final_state.get("critic_feedback", ""),
                "disclaimer": final_state.get("disclaimer_added", False)
            }
            
            logging.info(f"\n{'='*60}")
            logging.info(f"Response: Verdict={response['verdict']}, Score={response['score']}/100")
            logging.info(f"{'='*60}\n")
            
            return response
            
        except Exception as e:
            logging.error(f"Agent pipeline failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "report": {}
            }
    
    def get_user_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get user preferences from episodic memory"""
        memory = EpisodicMemory(user_id)
        return memory.get_preferences()
    
    def update_user_preferences(self, user_id: str, preferences: Dict[str, Any]) -> bool:
        """Update user preferences"""
        memory = EpisodicMemory(user_id)
        memory.update_preferences(preferences)
        return True
    
    def get_user_history(self, user_id: str) -> Dict[str, Any]:
        """Get user session history"""
        memory = EpisodicMemory(user_id)
        data = memory.data if memory.data is not None else {}
        return {
            "user_id": user_id,
            "preferences": memory.get_preferences(),
            "session_history": data.get("session_history", [])
        }