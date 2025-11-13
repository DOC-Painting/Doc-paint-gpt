#!/usr/bin/env python3
"""
Test script for Discovery Research Agent
Standalone test to verify the agent works correctly
"""

import asyncio
import sys
from pathlib import Path

# Add OpenManus to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "OpenManus"))

from app.agent.discovery_research_agent import run_discovery_research


async def test_discovery_agent():
    """Test the discovery research agent with various queries"""
    
    print("🔬 Discovery Research Agent Test")
    print("=" * 60)
    
    test_queries = [
        "Research the relationship between AI agent frameworks and browser automation performance",
        "Compare different web scraping techniques and their effectiveness",
        "Find information about the latest developments in autonomous AI agents",
        "Research how different programming languages handle concurrent operations"
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n📝 Test {i}: {query}")
        print("-" * 60)
        
        try:
            result = await run_discovery_research(query)
            
            if result["success"]:
                print(f"✅ Success: {result['success']}")
                print(f"🔍 Discoveries made: {result['discoveries_made']}")
                print(f"🧪 Experiments run: {result['experiments_run']}")
                print(f"📊 Session ID: {result['session_id']}")
                print(f"\n📋 Result preview:")
                print(result["result"][:500] + "..." if len(result["result"]) > 500 else result["result"])
            else:
                print(f"❌ Failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"❌ Exception: {e}")
        
        print("\n" + "=" * 60)
        
        # Add a small delay between tests
        await asyncio.sleep(1)
    
    print("\n✅ All tests completed!")


async def test_specific_discovery():
    """Test a specific discovery scenario in detail"""
    
    print("🔬 Detailed Discovery Test")
    print("=" * 60)
    
    query = "Research the best practices for browser automation and web scraping"
    
    print(f"Query: {query}\n")
    
    result = await run_discovery_research(query)
    
    if result["success"]:
        print("✅ Discovery Research Completed Successfully!")
        print(f"\n📊 Metrics:")
        print(f"   - Experiments run: {result['experiments_run']}")
        print(f"   - Discoveries made: {result['discoveries_made']}")
        print(f"   - Session ID: {result['session_id']}")
        
        print(f"\n📋 Full Results:")
        print(result["result"])
        
        # Check if knowledge base was saved
        kb_file = Path("/tmp/discovery_knowledge_base.json")
        if kb_file.exists():
            print(f"\n💾 Knowledge base saved to: {kb_file}")
            print(f"   File size: {kb_file.stat().st_size} bytes")
        else:
            print(f"\n⚠️ Knowledge base file not found at: {kb_file}")
    else:
        print(f"❌ Discovery failed: {result.get('error')}")


if __name__ == "__main__":
    print("Starting Discovery Research Agent Tests...\n")
    
    # Run specific detailed test
    asyncio.run(test_specific_discovery())
    
    print("\n" + "=" * 60)
    print("Running multiple query tests...\n")
    
    # Run multiple tests
    asyncio.run(test_discovery_agent())