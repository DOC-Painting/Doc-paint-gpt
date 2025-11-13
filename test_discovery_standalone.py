#!/usr/bin/env python3
"""
Standalone test for Discovery Research Agent
Avoids import issues by directly testing the agent
"""

import asyncio
import sys
from pathlib import Path

# Add OpenManus to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "OpenManus"))

# Direct imports to avoid dependency chain
from app.config import config
from app.llm import LLM
from app.tool import ToolCollection, Terminate
from app.tool.browser_use_tool import BrowserUseTool
from app.tool.web_search import WebSearch
from app.tool.python_execute import PythonExecute
from app.tool.str_replace_editor import StrReplaceEditor
from app.tool.ask_human import AskHuman
from app.tool.planning_tool import PlanningTool
from app.schema import Message, ToolChoice
from app.logger import logger
from app.browser_service import get_browser_service
from app.screenshot_manager import get_screenshot_manager
from app.extraction_helper import get_extraction_helper

# Import the agent class directly
from app.agent.discovery_research_agent import DiscoveryResearchAgent


async def test_discovery_agent_standalone():
    """Test the discovery research agent directly"""
    
    print("🔬 Discovery Research Agent - Standalone Test")
    print("=" * 60)
    
    try:
        # Create agent directly
        print("🔄 Creating Discovery Research Agent...")
        agent = await DiscoveryResearchAgent.create()
        
        # Test query
        query = "Research the best practices for browser automation and web scraping"
        print(f"📝 Test Query: {query}")
        print("-" * 60)
        
        # Add query to agent memory
        agent.update_memory("user", query)
        
        # Run discovery research
        print("🔬 Running discovery research...")
        discovery_results = await agent.discover_new_research_logic(query)
        
        # Print results
        print(f"✅ Discovery Research Completed!")
        print(f"\n📊 Metrics:")
        print(f"   - Experiments run: {len(discovery_results['experiments'])}")
        print(f"   - Patterns identified: {len(discovery_results['patterns_identified'])}")
        print(f"   - New capabilities: {len(discovery_results['new_capabilities_found'])}")
        print(f"   - Novel logic generated: {len(discovery_results.get('novel_research_logic', []))}")
        
        print(f"\n📋 Detailed Results:")
        print(f"Session: {discovery_results['session_id']}")
        print(f"Query Analysis: {discovery_results['query_analysis']}")
        
        print(f"\n🧪 Experiments:")
        for i, exp in enumerate(discovery_results['experiments']):
            print(f"   {i+1}. {exp['experiment_id']}: {'✅ Success' if exp['success'] else '❌ Failed'}")
            if exp['success']:
                print(f"      - Strategy: {exp['strategy_type']}")
                print(f"      - Duration: {exp['duration']:.2f}s")
        
        print(f"\n📊 Patterns Identified:")
        for pattern in discovery_results['patterns_identified']:
            print(f"   - {pattern['strategy_type']}: {pattern['recommendation']}")
            print(f"     Success Rate: {pattern['success_rate']:.2%}")
        
        print(f"\n🔍 New Capabilities Discovered:")
        for cap in discovery_results['new_capabilities_found'][:5]:  # Show first 5
            print(f"   - {cap['name']}: {cap['purpose']}")
        
        print(f"\n💡 Novel Research Logic:")
        for logic in discovery_results.get('novel_research_logic', []):
            print(f"   - {logic['logic_id']}: {logic.get('expected_benefit', 'Unknown')}")
        
        # Test the step method
        print(f"\n" + "=" * 60)
        print("🔄 Testing agent.step() method...")
        
        agent.update_memory("user", query)
        step_result = await agent.step()
        
        print(f"Step Result:\n{step_result[:300]}..." if len(step_result) > 300 else step_result)
        
        # Cleanup
        await agent.cleanup()
        
        print(f"\n✅ All tests completed successfully!")
        
        # Check knowledge base file
        kb_file = Path("/tmp/discovery_knowledge_base.json")
        if kb_file.exists():
            print(f"\n💾 Knowledge base saved: {kb_file} ({kb_file.stat().st_size} bytes)")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_simple_discovery():
    """Test with a simple query first"""
    
    print("🔬 Simple Discovery Test")
    print("=" * 40)
    
    try:
        agent = await DiscoveryResearchAgent.create()
        
        # Simple query
        query = "What is web scraping?"
        print(f"Query: {query}")
        
        agent.update_memory("user", query)
        result = await agent.step()
        
        print(f"\nResult: {result[:200]}...")
        
        await agent.cleanup()
        print("✅ Simple test completed")
        
        return True
        
    except Exception as e:
        print(f"❌ Simple test failed: {e}")
        return False


if __name__ == "__main__":
    print("Starting Discovery Research Agent - Standalone Tests\n")
    
    # Run simple test first
    success = asyncio.run(test_simple_discovery())
    
    if success:
        print("\n" + "=" * 60)
        print("Running full discovery test...\n")
        asyncio.run(test_discovery_agent_standalone())
    else:
        print("\n❌ Simple test failed, skipping full test")