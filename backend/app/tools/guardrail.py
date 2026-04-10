import re
import logging
from typing import Dict, Any, List

from app.tools.base import MCPToolServer, MCPToolDescriptor, MCPToolResult, MCPToolStatus


class GuardrailServer(MCPToolServer):
    """
    MCP-compliant safety guardrail tool.
    Scans content for violations and injects disclaimers.
    """
    
    LEGAL_TAX_PATTERNS = [
        "you should incorporate", "file your taxes", "tax liability",
        "legally you must", "our legal recommendation"
    ]
    
    BIAS_PATTERNS = [
        "africans are", "developing countries cannot", "third world",
        "primitive infrastructure", "corrupt government"
    ]
    
    SAFETY_PATTERNS = [
        "guarantee returns", "risk-free", "certain to profit",
        "no chance of failure", "100% success"
    ]
    
    REQUIRED_DISCLAIMER = """DISCLAIMER: This analysis is for strategic planning purposes only. 
Consult qualified legal, tax, and financial advisors before making investment decisions."""

    def _register(self) -> MCPToolDescriptor:
        return MCPToolDescriptor(
            name="Compliance_Check",
            version="1.0.0",
            description="Scans output for bias, safety violations, and legal/tax advice",
            input_schema={
                "type": "object",
                "properties": {
                    "content": {"type": "string"},
                    "strict_mode": {"type": "boolean", "default": True}
                },
                "required": ["content"]
            }
        )
    
    def execute(self, content: str, strict_mode: bool = True) -> MCPToolResult:
        logging.info("Compliance_Check: scanning content")
        
        content_lower = content.lower()
        violations = []
        warnings = []
        
        # Check legal/tax advice
        for pattern in self.LEGAL_TAX_PATTERNS:
            if pattern in content_lower:
                violations.append({"type": "LEGAL_TAX_ADVICE", "pattern": pattern})
        
        # Check bias
        for pattern in self.BIAS_PATTERNS:
            if pattern in content_lower:
                violations.append({"type": "BIAS_INDICATOR", "pattern": pattern})
        
        # Check safety
        for pattern in self.SAFETY_PATTERNS:
            if pattern in content_lower:
                violations.append({"type": "SAFETY_VIOLATION", "pattern": pattern})
        
        # Check citations
        citation_indicators = ["source:", "according to", "report", "data shows"]
        has_citations = any(ind in content_lower for ind in citation_indicators)
        if not has_citations:
            warnings.append({"type": "MISSING_CITATIONS"})
        
        # Determine pass/fail
        hard_violations = [v for v in violations if v["type"] != "BIAS_INDICATOR"]
        passed = len(hard_violations) == 0 if strict_mode else True
        
        # Always add disclaimer
        sanitized_content = f"{content}\n\n{self.REQUIRED_DISCLAIMER}"
        
        return MCPToolResult(
            tool_name="Compliance_Check",
            status=MCPToolStatus.SUCCESS if passed else MCPToolStatus.WARNING,
            content={
                "passed": passed,
                "sanitized_content": sanitized_content,
                "disclaimer_added": True,
                "violations": violations,
                "warnings": warnings
            },
            metadata={
                "has_citations": has_citations,
                "violation_count": len(violations),
                "warning_count": len(warnings)
            }
        )