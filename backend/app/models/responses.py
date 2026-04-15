from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional


class RistItem(BaseModel):

    category: str = Field(description="Rist category")
    level: str = Field(description="Low/Medium/High")
    description: str = Field(description="Risk description")
    mitigation: str = Field(description="Mitigation steps")


class FinancialForecast(BaseModel):
    country: str = Field(description="Country name")
    capex_usd: float = Field(description="Initial Investment")
    five_year_roi_pct: float = Field(description="5-year ROI percentage")
    npv_used: float = Field(description="Net Present Value used in calculations")
    payback_year: Any = Field(description="Payback period in years, can be 'N/A' if not applicable")
    carbon_pass: bool = Field(description="Meets carbon threshold")
    meets_criteria: bool = Field(description="Overall criteria met for financial viability")



class StrategicRoadMap(BaseModel):
    """Final validated output - this is what the agent must produce"""
    Executive_summary: str = Field(description="Structured risk analysis")
    Risk_Assesment: List[RistItem] = Field(description="Structured risk analysis")
    Financial_Forecast: List[FinancialForecast] = Field(description="Financial forecast for each country")
    Next_Steps: List[str] = Field(description="Order action items")

    Recommended_Country: str = Field(description="Final location recommendation")
    Carbon_Assessment: Dict[str, Any] = Field(description="Sustainability scoring")
    Disclaimer: str = Field(description="Legal/tax disclaimer")
    Metadata: Dict[str, Any] = Field(description="Agent run metadata")


    @validator("Risk_Assessment")
    def validate_risks(cls, v):
        if len(v) < 3:
            raise ValueError("Rist assessment must atleast 3 items")
        return v
    
    @validator("Financial_Forecast")
    def validate_forecast(cls, v):
        if len(v) < 2:
            raise ValueError("Financial forecast must cover at least 2 countries")
        return v
    
    @validator("Next_Steps")
    def validate_next_steps(cls, v):
        if len(v) < 3:
            raise ValueError("At least 3 next steps are required")
        return v
    

    