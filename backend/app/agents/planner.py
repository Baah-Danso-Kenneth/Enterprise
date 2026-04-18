import json
import logging
from typing import Dict, Any

from app.agents.base import A2AAgent, A2AAgentCard, A2ATask, A2ATaskStatus
from app.prompts import PLANNER_SYSTEM_PROMPT
from app.memory.episodic import EpisodicMemory


class PlannerAgent(A2AAgent):
    """
    Planner Agent - Decomposes business objectives into execution plans.
    
    Takes a business objective like "Analyze Nigeria vs Togo for data center expansion"
    and creates a structured plan with ordered steps.
    """
    
    def _register_card(self) -> A2AAgentCard:
        return A2AAgentCard(
            name="strategic-planner",
            version="1.0.0",
            description="Decomposes business objectives into structured execution plans",
            capabilities=["objective_decomposition", "research_planning", "tool_sequencing"],
            input_modes=["text"],
            output_modes=["structured_plan"],
            endpoint="in-process://planner-agent",
            skills=[{
                "name": "decompose_objective",
                "description": "Break business objective into research steps",
                "input": {"objective": "string", "preferences": "dict"},
                "output": {"plan": "dict"}
            }]
        )
    
    def process_task(self, task: A2ATask) -> A2ATask:
        """Process business objective and create execution plan"""
        task.update_status(A2ATaskStatus.WORKING)
        logging.info(f"PlannerAgent: processing objective")
        
        try:
            objective = task.objective
            context = task.context
            
            # Get user preferences from episodic memory
            user_id = context.get("user_id", "default")
            memory = EpisodicMemory(user_id)
            preferences = memory.get_preferences()
            
            # Build prompt with preferences
            episodic_context = f"""
User Preferences from past sessions:
- Carbon intensity threshold: ≤ {preferences.get('carbon_threshold', 0.25)} kgCO2/kWh
- Minimum ROI: {int(preferences.get('roi_threshold', 0.18) * 100)}% over 5 years
- Currency preference: {preferences.get('currency_preference', 'stable')}
"""
            
            human_prompt = f"""Business Objective: {objective}

{episodic_context}

Create an execution plan with these steps:
1. Market research for each country
2. Financial analysis for each country
3. Compliance check
4. Final synthesis

Return a JSON plan with steps array."""

            response = self._invoke_llm(PLANNER_SYSTEM_PROMPT, human_prompt)
            
            # Clean response
            clean = response.strip()
            if clean.startswith("```"):
                clean = clean.split("```")[1]
                if clean.startswith("json"):
                    clean = clean[4:]
            clean = clean.strip()
            
            plan = json.loads(clean)
            
            task.result = {
                "plan": plan,
                "preferences_used": preferences,
                "steps_count": len(plan.get("steps", []))
            }
            task.update_status(A2ATaskStatus.COMPLETED)
            
            logging.info(f"PlannerAgent: created plan with {len(plan.get('steps', []))} steps")
            
        except json.JSONDecodeError as e:
            logging.error(f"PlannerAgent: JSON parse failed: {e}")
            task.errors.append(f"JSON parse error: {e}")
            task.update_status(A2ATaskStatus.FAILED)
        except Exception as e:
            logging.error(f"PlannerAgent: error: {e}")
            task.errors.append(str(e))
            task.update_status(A2ATaskStatus.FAILED)
        
        self._record_task(task)
        return task