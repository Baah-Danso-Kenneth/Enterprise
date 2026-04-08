import logging
from typing import Dict, Any, List

from app.tools.base import MCPToolServer, MCPToolStatus, MCPToolResult, MCPToolDescriptor





class FinancialAnalyzerServer(MCPToolServer):
    """
    MCP-complaint financial analysis tool.
    Calculates 5-year ROI, NPV, and carbon-adjusted scoring.
    """

    def _register(self) -> MCPToolDescriptor:
        return MCPToolDescriptor(
            name="Financial_Analyzer",
            version="1.0.0",
            description="Calculates 5-year ROI, NPV, and sustainability score for investments",
            input_schema={
                "type": "object",
                "properties": {
                    "country": {"type": "string"},
                    "capex_usd": {"type": "number"},
                    "annual_revenue_usd": {"type": "number"},
                    "annual_opex_usd": {"type": "number"},
                    "carbon_intensity": {"type": "number"},
                    "renewable_pct": {"type": "number"},
                    "tax_rate": {"type": "number"},
                    "discount_rate": {"type": "number", "default": 0.12},
                    "currency_risk_factor": {"type": "number", "default": 1.0}
                },

                "required": ["country", "capex_usd", "annual_revenue_usd", "annual_opex_usd", "carbon_intensity", "renewable_pct", "tax_rate"]
            }
        )


    def execute(self, country: str, capex_usd: float, carbon_intensity: float,
                 annual_revenue_usd: float, renewable_pct: float,
                 tax_rate: float, discount_rate: float = 0.12, currency_risk_factor: float = 1.0,
                 carbon_threshold: float = 0.25, roi_threshold: float = 0.18
                 ) -> MCPToolResult:
        
        logging.info(f"Financial_Analyzer: caluculating for {country}")

        try:
            years = 5
            projections = []
            cumulative_cash_flow = capex_usd
            npv = capex_usd
            payback_year = None

            for year in range(1, years + 1):
                revenue = annual_revenue_usd * (1.08 ** (year - 1))
                revenue *= (currency_risk_factor ** year)
                opex = annual_revenue_usd * (1.04 ** (year - 1))
                ebitda = revenue - opex
                tax = max(0, ebitda * tax_rate)
                net_cash_flow = ebitda - tax
                dcf = net_cash_flow / ((1 + discount_rate) ** year)

                npv += dcf
                cumulative_cash_flow += net_cash_flow

                if cumulative_cash_flow >= 0 and payback_year is None:
                    payback_year = year
                
                projections.append({
                    "year": year,
                    "revenue_usd": round(revenue, 2),
                    "opex_usd": round(opex, 2),
                    "net_cash_flow": round(net_cash_flow,2),
                    "cummulative_cf": round(cumulative_cash_flow, 2)
                })

                total_net_profit = sum(p["net_cash_flow"] for p in projections)
                roi_pct = ((total_net_profit - capex_usd) / capex_usd) * 100

                carbon_pass = carbon_intensity <= carbon_threshold
                roi_pass = roi_pct >= (roi_threshold * 100)

                return MCPToolResult(
                    tool_name="Financial_Analyzer",
                    status=MCPToolStatus.SUCCESS,
                    content={
                        "country": country,
                        "capex_usd": capex_usd,
                        "five_year_roi_pct": round(roi_pct, 2),
                        "npv_usd": round(npv, 2),
                        "payback_year": payback_year or "Beyond 5 years",
                        "carbon_pass": carbon_pass,
                        "roi_pass": roi_pass,
                        "meets_criteria": carbon_pass and roi_pass,
                        "yearly_projections": projections,
                        "assumptions": {
                            "revenue_growth": "8% YoY",
                            "opex_growth": "4% YoY",
                            "discount_rate": f"{discount_rate * 100}%",
                            "carbon_threshold": carbon_threshold,
                            "roi_threshold": f"{roi_threshold * 100}%"
                        }
                    },

                    metadata={
                        "carbon_intensity": carbon_intensity,
                        "renewable_pct": renewable_pct,
                        "tax_rate": tax_rate
                    }
                )

        except Exception as e:
            logging.error(f"Financial_Analyzer error: {e}")
            return MCPToolResult(
                tool_name="Financial_Analyzer",
                status=MCPToolStatus.ERROR,
                content={"error": str(e)},
                metadata={"country": country}
            )


