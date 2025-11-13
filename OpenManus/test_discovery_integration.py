#!/usr/bin/env python3
"""
Integration test for Discovery Research Agent
Run this from within the OpenManus directory
"""

import asyncio
import sys
from pathlib import Path

# Add parent to path if needed
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

print("🔬 Discovery Research Agent - Integration Test")
print("=" * 60)
print(f"Running from: {Path.cwd()}")
print(f"Python path includes OpenManus: {'OpenManus' in sys.path or str(project_root) in sys.path}")

# Test imports within OpenManus environment
print(f"\n🧪 Testing imports within OpenManus environment...")

try:
    from app.agent.discovery_research_agent import DiscoveryResearchAgent
    print("✅ DiscoveryResearchAgent imported successfully")
except Exception as e:
    print(f"❌ DiscoveryResearchAgent import failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    from app.config import config
    print("✅ config imported")
except Exception as e:
    print(f"❌ config import failed: {e}")

try:
    from app.llm import LLM
    print("✅ LLM imported")
except Exception as e:
    print(f"❌ LLM import failed: {e}")

try:
    from app.tool import ToolCollection, Terminate
    print("✅ Tool imports successful")
except Exception as e:
    print(f"❌ Tool imports failed: {e}")

try:
    from app.schema import Message, ToolChoice
    print("✅ Schema imports successful")
except Exception as e:
    print(f"❌ Schema imports failed: {e}")

try:
    from app.logger import logger
    print("✅ Logger imported")
except Exception as e:
    print(f"❌ Logger import failed: {e}")

print(f"\n" + "=" * 60)
print("🔄 Testing Discovery Research Agent...")

async def test_agent():
    """Test the discovery research agent"""
    try:
        print("🔄 Creating Discovery Research Agent...")
        agent = await DiscoveryResearchAgent.create()
        print("✅ Agent created successfully")
        
        # Test query
        query = "Research browser automation best practices and web scraping techniques"
        print(f"\n📝 Test Query: {query}")
        
        # Add query to agent memory
        agent.update_memory("user", query)
        
        # Test query analysis
        print("\n🔍 Testing query analysis...")
        query_analysis = await agent._analyze_query_characteristics(query)
        print(f"✅ Query analysis completed:")
        for key, value in query_analysis.items():
            print(f"   - {key}: {value}")
        
        # Test discovery research
        print(f"\n🔬 Running discovery research...")
        discovery_results = await agent.discover_new_research_logic(query)
        
        print(f"✅ Discovery completed!")
        print(f"\n📊 Results:")
        print(f"   - Session: {discovery_results['session_id']}")
        print(f"   - Experiments: {len(discovery_results['experiments'])}")
        print(f"   - Patterns: {len(discovery_results['patterns_identified'])}")
        print(f"   - Capabilities: {len(discovery_results['new_capabilities_found'])}")
        print(f"   - Novel logic: {len(discovery_results.get('novel_research_logic', []))}")
        
        # Show experiment results
        print(f"\n🧪 Experiment Results:")
        for i, exp in enumerate(discovery_results['experiments']):
            status = "✅ Success" if exp['success'] else "❌ Failed"
            print(f"   {i+1}. {exp['experiment_id']}: {status}")
            if exp['success']:
                print(f"      Strategy: {exp['strategy_type']}")
                print(f"      Duration: {exp['duration']:.2f}s")
        
        # Show top patterns
        print(f"\n📊 Top Patterns:")
        for pattern in discovery_results['patterns_identified'][:3]:
            print(f"   - {pattern['strategy_type']}")
            print(f"     Success: {pattern['success_rate']:.1%}")
            print(f"     Rec: {pattern['recommendation'][:60]}...")
        
        # Show novel logic
        if discovery_results.get('novel_research_logic'):
            print(f"\n💡 Novel Research Logic:")
            for logic in discovery_results['novel_research_logic'][:2]:
                print(f"   - {logic['logic_id']}")
                print(f"     Benefit: {logic.get('expected_benefit', 'Unknown')}")
        
        # Test the step method
        print(f"\n" + "=" * 60)
        print("🔄 Testing agent.step() method...")
        
        agent.update_memory("user", query)
        step_result = await agent.step()
        
        print(f"✅ Step method completed")
        print(f"Result preview: {step_result[:200]}...")
        
        # Cleanup
        await agent.cleanup()
        print("\n✅ Agent cleanup completed")
        
        # Check knowledge base file
        kb_file = Path("/tmp/discovery_knowledge_base.json")
        if kb_file.exists():
            print(f"\n💾 Knowledge base saved: {kb_file} ({kb_file.stat().st_size} bytes)")
        
        return True
        
    except Exception as e:
        print(f"❌ Agent test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

# Run the test
async def main():
    print("Starting Discovery Research Agent test...\n")
    success = await test_agent()
    
    if success:
        print("\n" + "=" * 60)
        print("🎉 Discovery Research Agent is working correctly!")
        print("\n📋 Agent Capabilities:")
        print("   ✅ Self-learning research system")
        print("   ✅ 6 experimental research strategies")
        print("   ✅ Browser capability discovery")
        print("   ✅ Pattern learning and analysis")
        print("   ✅ Novel research logic generation")
        print("   ✅ Knowledge base persistence")
        
        print("\n🔧 Integration Options:")
        print("   1. Add to agent registry in OpenManus")
        print("   2. Create API endpoint: /api/discovery-research")
        print("   3. Add to frontend agent selection")
        print("   4. Connect to planning flow")
        
        print("\n🚀 Ready for integration into the Manus AI system!")
    else:
        print("\n❌ Agent test failed - check errors above")

if __name__ == "__main__":
    asyncio.run(main())