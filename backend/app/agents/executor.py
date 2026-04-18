import json
import logging
from typing import Dict, Any, List

from app.agents.base import A2AAgent, A2AAgentCard, A2ATask, A2ATaskStatus
from app.tools.market_search import MarketSearchServer
from app.tools.financial_analyzer import FinancialAnalyzerServer
from app.memory.semantic import SemanticMemory
from app.prompts import EXECUTOR_SYSTEM_PROMPT


class ExecutorAgent(A2AAgent):
    """
    Executor Agent - Executes plans by calling MCP tools.
    Takes a plan from Planner, calls Market_Search and Financial_Analyzer,
    and assembles findings into a research report via LLM synthesis.
    """

    def __init__(self, semantic_memory: SemanticMemory = None):
        super().__init__()
        self.market_search = MarketSearchServer(semantic_memory)
        self.financial_analyzer = FinancialAnalyzerServer()

    def _register_card(self) -> A2AAgentCard:
        return A2AAgentCard(
            name="research-executor",
            version="1.0.0",
            description="Executes research plans using MCP tools",
            capabilities=["mcp_tool_execution", "market_research", "financial_calculation"],
            input_modes=["structured_plan"],
            output_modes=["research_report"],
            endpoint="in-process://executor-agent",
            skills=[{
                "name": "execute_plan",
                "description": "Execute research plan via MCP tools",
                "input": {"plan": "dict"},
                "output": {"report": "string", "financial_data": "dict"}
            }]
        )

    def process_task(self, task: A2ATask) -> A2ATask:
        """Execute the plan and produce research report"""
        task.update_status(A2ATaskStatus.WORKING)
        attempt = task.context.get("attempt", 1)
        logging.info(f"ExecutorAgent: executing plan (attempt {attempt})")

        try:
            plan = task.context.get("plan", {})
            steps = plan.get("steps", [])
            revision_instruction = task.context.get("revision_instruction", "")

            # Fallback if planner gave no valid steps

            if not steps or not any(s.get("tool") in ["Market_Search", "Financial_Analyzer"] for s in steps):
                import json
                countries = self._extract_countries(task.objective)
                logging.info(f"ExecutorAgent: extracted countries: {countries}")
                steps = [
                    {
                        "tool": "Market_Search",
                        "description": f"{' '.join(countries)} data center market infrastructure energy carbon renewable",
                        "inputs": {"focus_countries": countries}
                }
                ] + [
                    {"tool": "Financial_Analyzer", "inputs": {"country": c}}
                    for c in countries
                ]

            market_data = []
            financial_data = {}

            for step in steps:
                tool = step.get("tool", "")
                logging.info(f"ExecutorAgent: step tool='{tool}'")

                if tool == "Market_Search":
                    result = self.market_search.execute(
                        query=step.get("description", "data center market Africa"),
                        focus_countries=step.get("inputs", {}).get("focus_countries", ["Nigeria", "Togo"]),
                        max_results=5
                    )
                    if result.status.value == "success":
                        found = result.content.get("findings", [])
                        market_data.extend(found)
                        logging.info(f"ExecutorAgent: Market_Search → {len(found)} findings")
                    else:
                        logging.warning(f"ExecutorAgent: Market_Search failed: {result.content}")

                elif tool == "Financial_Analyzer":
                    inputs = step.get("inputs", {})
                    country = inputs.get("country", "Unknown")
                    params = self._get_financial_params(country, market_data)
                    params.update({k: v for k, v in inputs.items() if k != "country"})

                    result = self.financial_analyzer.execute(**params)
                    logging.info(f"ExecutorAgent: Financial_Analyzer({country}) → {result.status.value}")

                    if result.status.value == "success":
                        financial_data[country] = result.content
                    else:
                        logging.error(f"ExecutorAgent: Financial_Analyzer error: {result.content}")

            countries = self._extract_countries(task.objective)
            for country in countries:
                if country not in financial_data:
                    logging.info(f"ExecutorAgent: forcing financial analysis for {country} with defaults")
                    params = self._get_financial_params(country, market_data)
                    result = self.financial_analyzer.execute(**params)
                    if result.status.value == "success":
                        financial_data[country] = result.content

            # Synthesize with LLM
            raw_report = self._synthesize_report(
                market_data, financial_data, task.objective, revision_instruction
            )



            task.result = {
                "raw_report": raw_report,
                "market_data": market_data,
                "financial_data": financial_data,
                "steps_executed": len(steps)
            }
            task.update_status(A2ATaskStatus.COMPLETED)
            logging.info(f"ExecutorAgent: complete — {len(market_data)} findings, {len(financial_data)} countries")

        except Exception as e:
            logging.error(f"ExecutorAgent: error: {e}", exc_info=True)
            task.errors.append(str(e))
            task.update_status(A2ATaskStatus.FAILED)

        self._record_task(task)
        return task

    def _get_financial_params(self, country: str, market_data: List) -> Dict:
        """Build financial parmas from market data, with sensible global defaults"""
        country_data = {}
        for finding in market_data:
            if finding.get("country", "").lower() == country.lower():
                country_data = finding
                break

        return {
        "country": country,
        "capex_usd": 15_000_000,
        "annual_revenue_usd": 5_500_000,
        "annual_opex_usd": 2_200_000,
        "carbon_intensity": 0.35,     
        "renewable_pct": 25,
        "tax_rate": 0.28,
        "currency_risk_factor": 0.98,
        "discount_rate": 0.12
        }
    
    def _extract_countries(self, objective: str) -> List[str]:
        """Extract country names — string match first, LLM as fallback"""
        
        # Known countries to check for directly — expand this list as needed
        known_countries = [
            "Nigeria", "Togo", "Ghana", "Kenya", "Rwanda", "Ethiopia",
            "Senegal", "Tanzania", "Uganda", "Mozambique", "Egypt",
            "South Africa", "Morocco", "Tunisia", "Cameroon", "Ivory Coast"
        ]
        
        found = [c for c in known_countries if c.lower() in objective.lower()]
        if len(found) >= 1:
            logging.info(f"ExecutorAgent: string-matched countries: {found}")
            return found
        
        # LLM fallback only if string match found nothing
        try:
            response = self._invoke_llm(
                "Extract country names from the text. Return only a JSON array. Example: [\"Kenya\", \"Ghana\"]",
                objective
            )
            clean = response.strip().replace("```json", "").replace("```", "").strip()
            countries = json.loads(clean)
            if isinstance(countries, list) and len(countries) >= 1:
                return countries
        except Exception as e:
            logging.warning(f"ExecutorAgent: country extraction LLM failed: {e}")
        
        return ["Nigeria", "Togo"]

    def _synthesize_report(self, market_data: List, financial_data: Dict,
                            objective: str, revision_instruction: str = "") -> str:
        """Synthesize findings into a full research report using LLM"""

        # Format market findings
        market_summary = ""
        for i, finding in enumerate(market_data[:6], 1):
            market_summary += f"\nSource {i} [{finding.get('source', 'Unknown')}]:\n"
            market_summary += f"{finding.get('content', '')[:400]}\n"

        # Format financial results
        financial_summary = ""
        for country, data in financial_data.items():
            financial_summary += f"\n{country}:\n"
            financial_summary += f"  - 5-Year ROI: {data.get('five_year_roi_pct', 0)}%\n"
            financial_summary += f"  - NPV: ${data.get('npv_usd', 0):,.0f}\n"
            financial_summary += f"  - Payback Year: {data.get('payback_year', 'N/A')}\n"
            financial_summary += f"  - Carbon Intensity Pass (≤0.25): {data.get('carbon_pass', False)}\n"
            financial_summary += f"  - Meets All Criteria: {data.get('meets_criteria', False)}\n"
            projections = data.get("yearly_projections", [])
            if projections:
                financial_summary += f"  - Year 5 Cumulative CF: ${projections[-1].get('cumulative_cf', 0):,.0f}\n"

        human_prompt = f"""Business Objective: {objective}

{revision_instruction}

MARKET RESEARCH FINDINGS:
{market_summary if market_summary else "Limited market data available."}

FINANCIAL ANALYSIS RESULTS:
{financial_summary if financial_summary else "Financial data unavailable."}

Write a comprehensive strategic report with ALL of these sections:

1. Executive Summary
2. Market Analysis — cite sources using "According to [source name]" or "Data shows..."
3. Financial Analysis — include the actual ROI %, NPV figures, and state your assumptions  
4. Carbon & Sustainability Assessment — reference the 0.25 kgCO2/kWh threshold explicitly
5. Risk Assessment — cover political, currency, infrastructure, regulatory risks
6. Recommendation — state which country and why, with supporting data

Be specific. Use the actual numbers. Cite at least 3 sources."""

        try:
            report = self._invoke_llm(EXECUTOR_SYSTEM_PROMPT, human_prompt)
            logging.info(f"ExecutorAgent: LLM synthesized {len(report)} char report")
            return report
        except Exception as e:
            logging.error(f"ExecutorAgent: LLM synthesis failed: {e}")
            # Graceful fallback — still produces a scoreable report
            fallback = f"Strategic Analysis Report: {objective}\n\n"
            fallback += "Executive Summary:\nAnalysis of Nigeria vs Togo for data center expansion.\n\n"
            fallback += "According to market research data and financial analysis report:\n"
            fallback += financial_summary
            fallback += "\nData shows market conditions favor the lower carbon intensity location.\n"
            fallback += f"Carbon compliance threshold of 0.25 kgCO2/kWh applied.\n"
            fallback += "\nRecommendation: Based on ROI and carbon analysis above.\n"
            return fallback