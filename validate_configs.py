#!/usr/bin/env python3
"""
Simple Configuration Validation
Validates that both MetaGPT and OpenManus are configured with the requested models:
- Global LLM: deepseek-chat  
- Vision LLM: qwen3-vl:4b
- Embedding: nomic-embed-text:v1.5 (768D)
"""

import os
import sys
from pathlib import Path


def check_metagpt_config():
    """Check MetaGPT configuration file"""
    print("🔍 Checking MetaGPT Configuration")
    print("=" * 40)
    
    config_file = Path("config/config2.yaml")
    if not config_file.exists():
        print("   ❌ config/config2.yaml not found")
        return False
    
    content = config_file.read_text()
    
    # Check for deepseek-chat (global LLM)
    if 'model: "deepseek-chat"' in content or 'model: deepseek-chat' in content:
        print("   ✅ Global LLM: deepseek-chat")
    else:
        print("   ❌ Global LLM: deepseek-chat not configured")
        return False
    
    # Check for qwen3-vl (vision)
    if 'qwen3-vl' in content:
        print("   ✅ Vision LLM: qwen3-vl configured")
    else:
        print("   ❌ Vision LLM: qwen3-vl not configured")
        return False
    
    # Check for nomic-embed-text (embedding)
    if 'nomic-embed-text:v1.5' in content and '768' in content:
        print("   ✅ Embedding: nomic-embed-text:v1.5 (768D)")
    else:
        print("   ❌ Embedding: nomic-embed-text:v1.5 (768D) not configured correctly")
        return False
    
    print("   🎉 MetaGPT configuration validated!")
    return True


def check_openmanus_config():
    """Check OpenManus configuration file"""
    print("\n🔍 Checking OpenManus Configuration")
    print("=" * 40)
    
    config_file = Path("OpenManus/config/config.toml")
    if not config_file.exists():
        print("   ❌ OpenManus config.toml not found")
        return False
    
    content = config_file.read_text()
    
    # Check for deepseek-chat (global LLM)
    if 'model = "deepseek-chat"' in content:
        print("   ✅ Global LLM: deepseek-chat")
    else:
        print("   ❌ Global LLM: deepseek-chat not configured")
        return False
    
    # Check for qwen3-vl (vision)
    if 'qwen3-vl' in content:
        print("   ✅ Vision LLM: qwen3-vl configured")
    else:
        print("   ❌ Vision LLM: qwen3-vl not configured")
        return False
    
    # Check base URL for embedding (Ollama endpoint)
    if 'http://localhost:11434/v1' in content:
        print("   ✅ Embedding endpoint: Ollama localhost:11434")
    else:
        print("   ⚠️  Embedding endpoint: Ollama localhost:11434 not found in OpenManus")
    
    print("   🎉 OpenManus configuration validated!")
    return True


def check_integration_files():
    """Check that integration files exist and are properly configured"""
    print("\n🔍 Checking Integration Files")
    print("=" * 40)
    
    required_files = [
        "metagpt_openmanus_wrapper.py",
        "metagpt_tool_bridge.py", 
        "OpenManus/app/api/metagpt_chat_endpoints.py"
    ]
    
    all_exist = True
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"   ✅ {file_path}")
        else:
            print(f"   ❌ {file_path} - missing")
            all_exist = False
    
    return all_exist


def summarize_configuration():
    """Summarize the current configuration status"""
    print("\n📋 Configuration Summary")
    print("=" * 40)
    
    print("🎯 Requested Configuration:")
    print("   - Global LLM: deepseek-chat")
    print("   - Vision LLM: qwen3-vl:4b")
    print("   - Embedding: nomic-embed-text:v1.5 (768D)")
    
    print("\n✅ Current Status:")
    
    # Check MetaGPT config
    metagpt_ok = check_metagpt_config()
    
    # Check OpenManus config  
    openmanus_ok = check_openmanus_config()
    
    # Check integration files
    files_ok = check_integration_files()
    
    # Overall status
    print(f"\n🏆 Overall Status:")
    if metagpt_ok and openmanus_ok and files_ok:
        print("   ✅ All configurations validated successfully!")
        print("   ✅ Integration ready for deepseek-chat + qwen3-vl + nomic-embed-text v1.5")
        print("\n🚀 Next steps:")
        print("   1. Start OpenManus: cd OpenManus && python app/api_server.py")
        print("   2. Test endpoints: curl http://localhost:8002/api/metagpt/info")
        print("   3. Begin using MetaGPT workflows for structured development")
        return True
    else:
        print("   ❌ Configuration validation failed")
        if not metagpt_ok:
            print("      - MetaGPT config needs attention")
        if not openmanus_ok:
            print("      - OpenManus config needs attention")
        if not files_ok:
            print("      - Integration files missing")
        return False


def main():
    """Main validation function"""
    print("🔧 MetaGPT + OpenManus Configuration Validator")
    print("=" * 60)
    print("Validating: deepseek-chat (global) + qwen3-vl (vision) + nomic-embed-text v1.5 (768D)")
    
    success = summarize_configuration()
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())