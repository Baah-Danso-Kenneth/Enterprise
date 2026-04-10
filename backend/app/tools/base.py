from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, Optional
from datetime import datetime


class MCPToolStatus(Enum):
    """ Standard status codes for all MCP tools"""
    SUCCESS = "success"
    FAILURE = "failure"
    PENDING = "pending"
    ERROR = "error"


@dataclass
class MCPToolResult:
    """
    Standardized return envelope for all MCP tools.
    Every tool returns this exact structure
    """

    tool_name: str
    status: MCPToolStatus
    content: Dict[str, Any]
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_name": self.tool_name,
            "status": self.status.value,
            "content": self.content,
            "metadata": self.metadata,
            "timestamp": self.timestamp
        }

    
@dataclass
class MCPToolDescriptor:
        """ Tool registration metadata - what the tool can do"""
        name: str
        description: str
        version: str
        input_schema: Dict[str, Any]


class MCPToolServer:
    """ Base class for all MCP - communication tools"""

    def __init__(self):
         self.descriptor = self._register()

    def _register(self) -> MCPToolDescriptor:
         """Register tool capabilities. Must be overridden"""
         raise NotImplementedError
    
    def execute(self, **kwargs) -> MCPToolResult:
         """ Execute the tool. Must be overriden."""
         raise NotImplementedError
    

    def __call__(self, **kwargs) -> Dict[str, Any]:
         """Make tool callable like a function"""
         result = self.execute(**kwargs)

         return result.to_dict()
