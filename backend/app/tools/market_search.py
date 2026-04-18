import logging
import requests
from typing import List, Dict, Any, Optional
from langchain_tavily import TavilySearch

from app.tools.base import MCPToolServer, MCPToolDescriptor, MCPToolResult, MCPToolStatus
from app.memory.semantic import SemanticMemory
from app.config import config


class MarketSearchServer(MCPToolServer):
    """
    MCP-compliant market research tool.
    Performs hybrid search: live web (Tavily) + semantic (FAISS).
    """
    
    def __init__(self, semantic_memory: Optional[SemanticMemory] = None):
        self.semantic_memory = semantic_memory
        self.tavily = TavilySearch(api_key=config.TAVILY_API_KEY, max_results=5)
        super().__init__()
    
    def _register(self) -> MCPToolDescriptor:
        return MCPToolDescriptor(
            name="Market_Search",
            version="1.0.0",
            description="Searches market data using web search and internal reports",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Research query"},
                    "focus_countries": {"type": "array", "items": {"type": "string"}},
                    "max_results": {"type": "integer", "default": 5}
                },
                "required": ["query"]
            }
        )
    
    def execute(self, query: str, focus_countries: List[str] = None, max_results: int = 5) -> MCPToolResult:
        """Execute market search"""
        logging.info(f"Market_Search: '{query[:60]}...'")
        
        findings = []
        
        # Stream 1: FAISS Semantic Retrieval (internal reports)
        if self.semantic_memory:
            try:
                enhanced_query = query
                if focus_countries:
                    enhanced_query = f"{query} {' '.join(focus_countries)}"
                
                rag_results = self.semantic_memory.search(enhanced_query, k=3)
                for doc in rag_results:
                    findings.append({
                        "source": doc["metadata"].get("source", "Internal Report"),
                        "type": "semantic_retrieval",
                        "content": doc["content"][:500],
                        "country": doc["metadata"].get("country", "unknown"),
                        "relevance": "high"
                    })
                logging.info(f"  RAG: {len(rag_results)} results")
            except Exception as e:
                logging.warning(f"  RAG failed: {e}")
        
        # Stream 2: Tavily Live Web Search
        try:
            web_query = query
            if focus_countries:
                web_query = f"{query} {' '.join(focus_countries)} 2026"
            
            web_results = self.tavily.invoke(web_query)
            results_list = web_results.get("results", []) if isinstance(web_results, dict) else web_results
            
            for result in results_list[:max_results]:
                findings.append({
                    "source": result.get("url", "Web Search"),
                    "type": "live_web_search",
                    "content": result.get("content", "")[:500],
                    "country": "web",
                    "relevance": "medium"
                })
            logging.info(f"  Tavily: {len(results_list)} results")
        except Exception as e:
            logging.warning(f"  Tavily failed: {e}")
        
        if not findings:
            return MCPToolResult(
                tool_name="Market_Search",
                status=MCPToolStatus.WARNING,
                content={"findings": [], "message": "No results found"},
                metadata={"query": query}
            )
        
        return MCPToolResult(
            tool_name="Market_Search",
            status=MCPToolStatus.SUCCESS,
            content={
                "findings": findings,
                "total_results": len(findings),
                "query": query
            },
            metadata={
                "rag_count": len([f for f in findings if f["type"] == "semantic_retrieval"]),
                "web_count": len([f for f in findings if f["type"] == "live_web_search"])
            }
        )