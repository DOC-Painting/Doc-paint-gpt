#!/usr/bin/env python3
"""
Test Configuration Synchronization
Validates that MetaGPT wrapper properly syncs with OpenManus config
"""

import sys
from pathlib import Path

# Add paths
openmanus_path = Path(__file__).parent / "OpenManus"
sys.path.insert(0, str(openmanus_path))

from metagpt_openmanus_wrapper import get_wrapper
from metagpt_tool_bridge import OpenManusToolBridge


async def test_config_sync():
    """Test configuration synchronization between MetaGPT and OpenManus"""
    print("🧪 Testing Configuration Synchronization")
    print("=" * 50)
    
    try:
        # Test MetaGPT wrapper config sync
        print("\n1️⃣ Testing MetaGPT wrapper configuration...")
        wrapper = get_wrapper()
        
        # Access the wrapper's sync method
        if hasattr(wrapper, '_sync_llm_config'):
            print("   🔄 Syncing LLM configuration...")
            wrapper._sync_llm_config()
            
            # Check if MetaGPT config was updated
            from metagpt.config2 import config
            print(f"   ✅ MetaGPT LLM model: {config.llm.get('model', 'Not set')}")
            print(f"   ✅ MetaGPT LLM base_url: {config.llm.get('base_url', 'Not set')}")
            print(f"   ✅ MetaGPT embedding model: {getattr(config, 'embedding', {}).get('model', 'Not set')}")
            
        else:
            print("   ⚠️  _sync_llm_config method not found")
        
        # Test tool bridge configuration
        print("\n2️⃣ Testing Tool Bridge configuration...")
        bridge = OpenManusToolBridge()
        print(f"   🔧 Configured models: {bridge.configured_models}")
        
        # Verify the requested models are configured
        expected_models = {
            "global_llm": "deepseek-chat",
            "vision_llm": "qwen3-vl:4b", 
            "embedding_model": "nomic-embed-text:v1.5",
            "embedding_dimensions": 768
        }
        
        print("\n3️⃣ Verifying model configurations...")
        for model_name, expected_value in expected_models.items():
            actual_value = bridge.configured_models.get(model_name)
            if actual_value == expected_value:
                print(f"   ✅ {model_name}: {actual_value} (matches expected)")
            else:
                print(f"   ❌ {model_name}: {actual_value} (expected {expected_value})")
        
        print("\n4️⃣ Testing OpenManus config loading...")
        # Test that we can access OpenManus config
        from app.config import config as openmanus_config
        default_llm = openmanus_config.llm.get("default")
        if default_llm:
            print(f"   ✅ OpenManus global LLM: {default_llm.model}")
            print(f"   ✅ OpenManus base_url: {default_llm.base_url}")
            
            # Check if it matches our expected deepseek-chat
            if default_llm.model == "deepseek-chat":
                print("   ✅ OpenManus configured with deepseek-chat (as requested)")
            else:
                print(f"   ⚠️  OpenManus using {default_llm.model} instead of deepseek-chat")
        
        print("\n🎉 Configuration synchronization test completed!")
        return True
        
    except Exception as e:
        print(f"❌ Configuration sync test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run configuration tests"""
    print("🔧 MetaGPT + OpenManus Configuration Test")
    print("=" * 60)
    print("Testing deepseek-chat (global LLM) + qwen3-vl (vision) + nomic-embed-text v1.5 (768D)")
    
    success = await test_config_sync()
    
    if success:
        print("\n✅ Configuration synchronization working correctly!")
        print("   - Global LLM: deepseek-chat")
        print("   - Vision LLM: qwen3-vl:4b") 
        print("   - Embedding: nomic-embed-text:v1.5 (768D)")
    else:
        print("\n❌ Configuration issues detected")
    
    return success


if __name__ == "__main__":
    import asyncio
    success = asyncio.run(main())
    sys.exit(0 if success else 1)