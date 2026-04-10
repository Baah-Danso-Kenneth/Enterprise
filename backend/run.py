#!/usr/bin/env python
"""
Entry point for the Enterprise Strategy Architect.
Run with: python run.py
"""

import uvicorn
import logging

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("\n" + "=" * 70)
    print(" ENTERPRISE STRATEGY ARCHITECT")
    print("=" * 70)
    print("\nAn autonomous AI agent for business expansion analysis")
    print("\nFeatures:")
    print(" Plan-Execute-Review loop with self-correction")
    print(" Tri-memory (Semantic, Episodic, Procedural)")
    print("  MCP tools (Market Search, Financial Analyzer)")
    print("  A2A agents (Planner, Executor, Critic)")
    print("  LangGraph with conditional edges")
    print(" Guardrails with safety scanning")
    print("\n" + "=" * 70)
    print("\nStarting server...\n")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )