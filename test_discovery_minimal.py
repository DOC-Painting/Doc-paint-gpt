#!/usr/bin/env python3
"""
Minimal test for Discovery Research Agent
Tests the agent without full OpenManus dependencies
"""

import asyncio
import sys
from pathlib import Path

# Add OpenManus to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "OpenManus"))

# Test basic imports first
print("🔍 Testing basic imports...")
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

print("\n" + "=" * 60)
print("🧪 Testing Discovery Research Agent...")

# Now test the discovery agent
try:
    # Import directly from the module file
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "discovery_research_agent", 
        str(project_root / "OpenManus/app/agent/discovery_research_agent.py")
    )
    discovery_module = importlib.util.module_from_spec(spec)
    
    # Add required imports to module
    discovery_module.config = config
    discovery_module.LLM = LLM
    discovery_module.ToolCollection = ToolCollection
    discovery_module.Terminate = Terminate
    discovery_module.Message = Message
    discovery_module.ToolChoice = ToolChoice
    discovery_module.logger = logger
    
    # Load the module
    spec.loader.exec_module(discovery_module)
    
    print("✅ Discovery research agent module loaded")
    
    # Test creating the agent
    async def test_agent():
        print("\n🔄 Creating Discovery Research Agent...")
        try:
            agent = await discovery_module.DiscoveryResearchAgent.create()
            print("✅ Agent created successfully")
            
            # Test query analysis
            query = "Research browser automation best practices"
            print(f"\n📝 Test Query: {query}")
            
            print("🔍 Analyzing query characteristics...")
            query_analysis = await agent._analyze_query_characteristics(query)
            print(f"✅ Query analysis: {query_analysis}")
            
            # Test discovery research
            print("\n🔬 Running discovery research...")
            discovery_results = await agent.discover_new_research_logic(query)
            
            print(f"✅ Discovery completed!")
            print(f"   - Experiments: {len(discovery_results['experiments'])}")
            print(f"   - Patterns: {len(discovery_results['patterns_identified'])}")
            print(f"   - Capabilities: {len(discovery_results['new_capabilities_found'])}")
            print(f"   - Novel logic: {len(discovery_results.get('novel_research_logic', []))}")
            
            # Show patterns
            print(f"\n📊 Top Patterns:")
            for pattern in discovery_results['patterns_identified'][:3]:
                print(f"   - {pattern['strategy_type']}: {pattern['recommendation']}")
            
            # Cleanup
            await agent.cleanup()
            print("\n✅ Agent cleanup completed")
            
            return True
            
        except Exception as e:
            print(f"❌ Agent test failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    # Run the test
    success = asyncio.run(test_agent())
    
    if success:
        print("\n" + "=" * 60)
        print("🎉 Discovery Research Agent is working!")
        print("\nTo integrate into the main system:")
        print("1. Add to agent registry in OpenManus")
        print("2. Create API endpoint: /api/discovery-research")
        print("3. Add frontend UI component")
        print("4. Connect to planning flow")
    else:
        print("\n❌ Agent test failed")
        
except Exception as e:
    print(f"❌ Module loading failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("Test completed")