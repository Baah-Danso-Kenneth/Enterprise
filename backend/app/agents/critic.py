import json
import logging
from typing import Dict, Any, List

from app.agents.base import A2AAgent, A2AAgentCard, A2ATask, A2ATaskStatus
from app.prompts import CRITIC_SYSTEM_PROMPT
from app.memory.episodic import EpisodicMemory


class CriticAgent(A2AAgent):
    """
    Critic Agent - Evaluates reports and triggers self-correction.
    
    Scores reports on:
    - Citations (25 points)
    - Financial logic (25 points)
    - Carbon compliance (20 points)
    - Preference alignment (15 points)
    - Completeness (15 points)
    """
    
    def _register_card(self) -> A2AAgentCard:
        return A2AAgentCard(
            name="quality-critic",
            version="1.0.0",
            description="Evaluates strategic reports and triggers self-correction",
            capabilities=["report_evaluation", "citation_verification", "self_correction_routing"],
            input_modes=["research_report"],
            output_modes=["verdict", "score"],
            endpoint="in-process://critic-agent",
            skills=[{
                "name": "evaluate_report",
                "description": "Score and verdict research report",
                "input": {"report": "string", "financial_data": "dict"},
                "output": {"verdict": "string", "score": "float"}
            }]
        )
    
    def process_task(self, task: A2ATask) -> A2ATask:
        """Evaluate report and issue verdict"""
        task.update_status(A2ATaskStatus.WORKING)
        logging.info(f"CriticAgent: evaluating report")
        
        try:
            raw_report = task.context.get("raw_report", "")
            financial_data = task.context.get("financial_data", {})
            attempt = task.context.get("attempt", 1)
            
            # Score the report
            evaluation = self._score_report(raw_report, financial_data)
            total_score = evaluation["total_score"]
            issues = evaluation["issues"]
            
            # Determine verdict
            if attempt >= 3:
                verdict = "PASS"
            elif total_score >= 70 and not self._has_high_severity(issues):
                verdict = "PASS"
            elif self._has_revise_calculation(issues):
                verdict = "REVISE_CALCULATION"
            elif self._has_revise_research(issues):
                verdict = "REVISE_RESEARCH"
            else:
                verdict = "PASS"
            
            task.result = {
                "verdict": verdict,
                "score": total_score,
                "feedback": evaluation["feedback"],
                "scores": evaluation["scores"],
                "issues": issues,
                "attempt": attempt
            }
            task.update_status(A2ATaskStatus.COMPLETED)
            
            logging.info(f"CriticAgent: verdict={verdict}, score={total_score}/100")
            
        except Exception as e:
            logging.error(f"CriticAgent: error: {e}")
            task.errors.append(str(e))
            task.update_status(A2ATaskStatus.FAILED)
        
        self._record_task(task)
        return task
    
    def _score_report(self, report: str, financial_data: Dict) -> Dict:
        """Score report across 5 dimensions"""
        report_lower = report.lower()
        issues = []
        scores = {}
        
        # Citations (25 points)
        citation_markers = ["according to", "source:", "report", "data shows"]
        citation_count = sum(1 for m in citation_markers if m in report_lower)
        scores["citations"] = min(25, citation_count * 8)
        if scores["citations"] < 15:
            issues.append({"dimension": "citations", "severity": "HIGH", "route_to": "REVISE_RESEARCH"})
        
        # Financial logic (25 points)
        financial_markers = ["roi", "npv", "capex", "assumption", "growth rate"]
        fin_count = sum(1 for m in financial_markers if m in report_lower)
        scores["financial_logic"] = min(25, fin_count * 5)
        
        # Both countries must have financial data
 
        financial_keys_lower = [k.lower() for k in financial_data.keys()]
        has_country_1 = len(financial_keys_lower) > 0
        has_country_2 = len(financial_keys_lower) > 1

        if not  has_country_1 or not has_country_2:
            scores["financial_logic"] = max(0, scores["financial_logic"] - 10)
            issues.append({"dimension": "financial_logic", "severity": "HIGH", "route_to": "REVISE_CALCULATION"})
        
        # Carbon compliance (20 points)
        carbon_threshold = 0.25
        if str(carbon_threshold) in report_lower:
            scores["carbon_compliance"] = 20
        else:
            scores["carbon_compliance"] = 5
            issues.append({"dimension": "carbon_compliance", "severity": "MEDIUM", "route_to": "REVISE_RESEARCH"})
        
        # Preference alignment (15 points)
        preference_terms = ["carbon", "sustainable", "renewable", "green"]
        pref_count = sum(1 for t in preference_terms if t in report_lower)
        scores["preference_alignment"] = min(15, pref_count * 4)
        
        # Completeness (15 points)
        required = ["executive summary", "recommendation", "risk", "nigeria", "togo"]
        section_count = sum(1 for s in required if s in report_lower)
        scores["completeness"] = min(15, section_count * 3)
        
        total_score = sum(scores.values())
        
        feedback = self._generate_feedback(scores, total_score)
        
        return {
            "scores": scores,
            "total_score": total_score,
            "feedback": feedback,
            "issues": issues
        }
    
    def _has_high_severity(self, issues: List) -> bool:
        return any(i.get("severity") == "HIGH" for i in issues)
    
    def _has_revise_calculation(self, issues: List) -> bool:
        return any(i.get("route_to") == "REVISE_CALCULATION" for i in issues)
    
    def _has_revise_research(self, issues: List) -> bool:
        return any(i.get("route_to") == "REVISE_RESEARCH" for i in issues)
    
    def _generate_feedback(self, scores: Dict, total: float) -> str:
        """Generate human-readable feedback"""
        if total >= 80:
            return f"Excellent report. Score: {total}/100"
        elif total >= 60:
            return f"Good report but needs improvement. Score: {total}/100. Work on: {', '.join([k for k,v in scores.items() if v < 15])}"
        else:
            return f"Report needs revision. Score: {total}/100. Missing: {', '.join([k for k,v in scores.items() if v < 10])}"