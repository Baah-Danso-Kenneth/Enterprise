from typing import Dict, Any, Optional
from app.memory.base import MemoryBase


class ProceduralMemory(MemoryBase):
    """
    Procedural Memory - Stores best practices and rules .
    Injected into the guide agent behavior
    """

    def __init__(self):
        self.rules = self._load_rules()


    def _load_rules(self) -> Dict[str, str]:
        """ Load Procedural rules"""

        return {
            "analysis": """
            Strategic Analysis Rules:
            1. Always compare at least 2 options
            2. Include carbon intensity analysis
            3. Show ROI calculations with assumptions
            4. Cite sources for all claims
            5. Flag data older than 12 months
          """,
          
            "financial": """
            Financial Analysis Rules:
            1. Use 5-year Projection horizon
            2. Include NPV and payback period
            3. Account for currency risk
            4. Show sensitivity to key assumptions
      """,

        "risk": """
            Risk Assesment Rules:
            1. Assess: Political, Currency, Infrastructure, Regulatory, ESG
            2. Rate each: Low/Medium/High
            3. Every High risk needs mitigation
        """,

        "safety": """
            Safety Rules:
            1. Never give legal or tax advice
            2. Add disclaimer: "Consult qualified advisors"
            3. Flag any guaranteed returns claims
            """
        }
    

    def get_rule(self, rule_name: str) -> str:
        """ Get a specific rule set """
        return self.rules.get(rule_name, "")
    

    def get_all_rules(self) -> str:
        """ Get all rules as formatted string"""

        return "\n\n".join([f"### {k.upper()}: \n{v}" for k, v in self.rules.items()])
    
    def get_prompt_injection(self, context: str = "analysis") -> str:
        """ Get formatted rules for prompt injection"""
        return f"""
        PROCEDURAL MEMORY - BEST PRACTICES :

        {self.get_rule(context)}

        FOLLOW THESE RULES CAREFULLY.

        """
    

    def store(self, key: str, value: Any) -> bool:
        self.rules[key] = value
        return True


    def retrieve(self, key: str) -> Optional[Any]:
        return self.get_rule(key)
    
    def update(self, key: str, value: Any) -> bool:
        return self.store(key, value)
    
    def delete(self, key: str) -> bool:
        if key in self.rules:
            del self.rules[key]
            return True
        return False