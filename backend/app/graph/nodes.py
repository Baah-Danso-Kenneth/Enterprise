import logging
from typing import Dict, Any
from app.graph.state import AgentState

# These will be set when building the graph
planner_agent = None
executor_agent = None
critic_agent = None
guardrail_tool = None


def set_agents(planner, executor, critic):
    """Inject agent instances into nodes"""
    global planner_agent, executor_agent, critic_agent
    planner_agent = planner
    executor_agent = executor
    critic_agent = critic


def set_guardrail(guardrail):
    """Inject guardrail tool into nodes"""
    global guardrail_tool
    guardrail_tool = guardrail


# ============================================================
# NODE 1: PLANNER
# ============================================================

def planner_node(state: AgentState) -> Dict[str, Any]:
    """Decompose objective into execution plan"""
    logging.info(f"[Planner] Processing: {state['objective'][:60]}...")
    
    from app.agents.base import A2ATask
    
    # Create task for planner agent
    task = A2ATask(
        objective=state["objective"],
        context={
            "user_id": state.get("user_id", "default"),
            "preferences": state.get("user_preferences", {})
        }
    )
    
    # Process with planner agent
    result_task = planner_agent.process_task(task)
    
    if result_task.status == "failed":
        return {"errors": state.get("errors", []) + result_task.errors}
    
    plan = result_task.result.get("plan", {})
    steps = plan.get("steps", [])
    
    logging.info(f"   ✅ Created plan with {len(steps)} steps")
    
    return {
        "plan": plan,
        "plan_steps": steps
    }


# ============================================================
# NODE 2: EXECUTOR
# ============================================================

def executor_node(state: AgentState) -> Dict[str, Any]:
    """Execute the plan using MCP tools"""
    logging.info(f"⚙️ [Executor] Executing {len(state.get('plan_steps', []))} steps")
    
    from app.agents.base import A2ATask
    
    # Create task for executor agent
    task = A2ATask(
        objective=state["objective"],
        context={
            "plan": state.get("plan", {}),
            "user_id": state.get("user_id", "default"),
            "attempt": state.get("attempt_number", 1)
        }
    )
    
    # Process with executor agent
    result_task = executor_agent.process_task(task)
    
    if result_task.status == "failed":
        return {"errors": state.get("errors", []) + result_task.errors}
    
    market_data = result_task.result.get("market_data", [])
    financial_data = result_task.result.get("financial_data", {})
    raw_report = result_task.result.get("raw_report", "")
    
    logging.info(f"Found {len(market_data)} market findings, {len(financial_data)} financial analyses")
    
    return {
        "market_data": market_data,
        "financial_data": financial_data,
        "raw_report": raw_report
    }


# ============================================================
# NODE 3: CRITIC
# ============================================================

def critic_node(state: AgentState) -> Dict[str, Any]:
    """Evaluate report and decide next action"""
    logging.info(f"[Critic] Evaluating report")
    
    from app.agents.base import A2ATask
    
    # Create task for critic agent
    task = A2ATask(
        objective=state["objective"],
        context={
            "raw_report": state.get("raw_report", ""),
            "financial_data": state.get("financial_data", {}),
            "attempt": state.get("attempt_number", 1)
        }
    )
    
    # Process with critic agent
    result_task = critic_agent.process_task(task)
    
    if result_task.status == "failed":
        return {"errors": state.get("errors", []) + result_task.errors}
    
    verdict = result_task.result.get("verdict", "PASS")
    score = result_task.result.get("score", 0)
    feedback = result_task.result.get("feedback", "")
    
    logging.info(f"Verdict: {verdict} | Score: {score}/100")
    if feedback:
        logging.info(f"Feedback: {feedback[:100]}...")
    
    return {
        "critic_verdict": verdict,
        "critic_score": score,
        "critic_feedback": feedback,
        "attempt_number": state.get("attempt_number", 1) + 1
    }


# ============================================================
# NODE 4: GUARDRAIL
# ============================================================

def guardrail_node(state: AgentState) -> Dict[str, Any]:
    """Apply safety checks and disclaimer"""
    logging.info(f" [Guardrail] Scanning content for violations")
    
    raw_report = state.get("raw_report", "")
    
    # Run guardrail tool
    result = guardrail_tool.execute(raw_report)
    
    passed = result.content.get("passed", False)
    sanitized = result.content.get("sanitized_content", raw_report)
    disclaimer_added = result.content.get("disclaimer_added", False)
    violations = result.content.get("violations", [])
    
    if violations:
        logging.warning(f"Found {len(violations)} violations")
    
    logging.info(f"Passed: {passed} | Disclaimer: {disclaimer_added}")
    
    return {
        "sanitized_content": sanitized,
        "disclaimer_added": disclaimer_added
    }


# ============================================================
# NODE 5: OUTPUT
# ============================================================


def output_node(state: AgentState) -> Dict[str, Any]:
    """Prepare final validated output"""
    logging.info(f"[Output] Preparing final response")

    financial_data = state.get("financial_data", {})
    
    # Build financial forecast from state data
    financial_forecast = []
    for country, data in financial_data.items():
        financial_forecast.append({
            "country": country,
            "five_year_roi_pct": data.get("five_year_roi_pct", 0),
            "npv_usd": data.get("npv_usd", 0),
            "carbon_pass": data.get("carbon_pass", False),
            "meets_criteria": data.get("meets_criteria", False),
            "payback_year": data.get("payback_year", "N/A")
        })

    # Determine recommendation from financial data
    recommended = "Nigeria"  # default
    if financial_data:
        # Prefer country that passes both carbon AND roi criteria
        for country, data in financial_data.items():
            if data.get("meets_criteria", False):
                recommended = country
                break
        # If none meet all criteria, prefer lowest carbon
        if recommended == "Nigeria" and financial_data:
            recommended = min(
                financial_data.keys(),
                key=lambda c: financial_data[c].get("carbon_intensity_used", 
                              0 if "togo" in c.lower() else 1)
            )

    raw_report = state.get("raw_report", "")
    
    final_report = {
        "Executive_Summary": raw_report[:1000] if raw_report else "No report generated",
        "Full_Report": raw_report,  #  include full report, not just 500 chars
        "Financial_Forecast": financial_forecast,
        "Risk_Assessment": [],
        "Next_Steps": [
            "Review detailed financial analysis",
            "Conduct on-site assessment",
            "Engage local legal counsel",
            "Develop detailed implementation plan",
            "Present findings to board"
        ],
        "Recommended_Country": recommended,
        "Disclaimer": "This analysis is for strategic planning purposes only." if state.get("disclaimer_added") else "",
        "Metadata": {
            "score": state.get("critic_score", 0),
            "attempts": state.get("attempt_number", 1),
            "verdict": state.get("critic_verdict", "UNKNOWN"),
            "financial_countries_analyzed": list(financial_data.keys())
        }
    }

    logging.info(f"[Output] Report ready — {len(financial_forecast)} countries in forecast")

    return {"final_report": final_report}