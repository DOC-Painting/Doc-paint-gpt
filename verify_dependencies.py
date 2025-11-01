#!/usr/bin/env python3
"""
Dependency Verification Script for OpenManus + MetaGPT Integration
Checks that all required dependencies are installed and can be imported
"""

import sys
from pathlib import Path

# Colors for terminal output
GREEN = '\033[0;32m'
RED = '\033[0;31m'
YELLOW = '\033[1;33m'
BLUE = '\033[0;34m'
NC = '\033[0m'  # No Color

def check_import(module_name, package_name=None):
    """Try to import a module and report status"""
    package_name = package_name or module_name
    try:
        __import__(module_name)
        print(f"{GREEN}✅ {package_name:20s} - OK{NC}")
        return True
    except ImportError as e:
        print(f"{RED}❌ {package_name:20s} - MISSING{NC}")
        print(f"   Error: {e}")
        return False

def check_version(module_name, attr='__version__', package_name=None):
    """Import a module and show its version"""
    package_name = package_name or module_name
    try:
        mod = __import__(module_name)
        version = getattr(mod, attr, 'unknown')
        print(f"{GREEN}✅ {package_name:20s} - v{version}{NC}")
        return True
    except ImportError as e:
        print(f"{RED}❌ {package_name:20s} - MISSING{NC}")
        return False

print(f"\n{BLUE}{'='*60}{NC}")
print(f"{BLUE}OpenManus + MetaGPT Dependency Verification{NC}")
print(f"{BLUE}{'='*60}{NC}\n")

# Python version check
print(f"{YELLOW}Python Version:{NC}")
print(f"  {sys.version}")
print(f"  Executable: {sys.executable}\n")

# Critical dependencies for api_server.py
print(f"{YELLOW}Critical API Server Dependencies:{NC}")
results = []

results.append(check_version('fastapi', package_name='fastapi'))
results.append(check_version('uvicorn', package_name='uvicorn'))
results.append(check_version('pydantic', package_name='pydantic'))
results.append(check_version('loguru', package_name='loguru'))
results.append(check_version('docker', package_name='docker'))

print(f"\n{YELLOW}SSE & WebSocket Dependencies:{NC}")
results.append(check_import('sse_starlette.sse', 'sse-starlette'))
results.append(check_import('fastapi.middleware.cors', 'fastapi (CORS)'))

print(f"\n{YELLOW}LLM Client Dependencies:{NC}")
results.append(check_version('openai', package_name='openai'))
results.append(check_version('tiktoken', package_name='tiktoken'))
results.append(check_version('tenacity', package_name='tenacity'))

print(f"\n{YELLOW}Configuration Dependencies:{NC}")
results.append(check_import('tomllib', 'tomllib (Python 3.11+)'))
results.append(check_version('yaml', '__version__', 'pyyaml'))

print(f"\n{YELLOW}Optional Dependencies:{NC}")
results.append(check_import('boto3', 'boto3 (AWS Bedrock)'))
results.append(check_import('playwright', 'playwright'))
results.append(check_import('browser_use', 'browser-use'))

# Test OpenManus modules
print(f"\n{YELLOW}OpenManus Module Imports:{NC}")

# Add OpenManus to path
openmanus_path = Path(__file__).parent / "OpenManus"
if openmanus_path.exists():
    sys.path.insert(0, str(openmanus_path))
    
    results.append(check_import('app.config', 'app.config'))
    results.append(check_import('app.logger', 'app.logger'))
    results.append(check_import('app.llm', 'app.llm'))
    results.append(check_import('app.schema', 'app.schema'))
else:
    print(f"{RED}❌ OpenManus directory not found at {openmanus_path}{NC}")

# Test MetaGPT imports (if installed)
print(f"\n{YELLOW}MetaGPT Imports:{NC}")
metagpt_root = Path(__file__).parent
sys.path.insert(0, str(metagpt_root))

results.append(check_import('metagpt', 'metagpt'))
if 'metagpt' in sys.modules:
    results.append(check_import('metagpt.roles.product_manager', 'metagpt.roles'))
    results.append(check_import('metagpt.llm', 'metagpt.llm'))

# Summary
print(f"\n{BLUE}{'='*60}{NC}")
passed = sum(results)
total = len(results)
success_rate = (passed / total * 100) if total > 0 else 0

if passed == total:
    print(f"{GREEN}✅ All {total} dependency checks passed!{NC}")
    print(f"{GREEN}   System is ready to run.{NC}")
    sys.exit(0)
else:
    print(f"{RED}❌ {total - passed} of {total} checks failed ({success_rate:.1f}% success){NC}")
    print(f"\n{YELLOW}To install missing dependencies:{NC}")
    print(f"  cd {Path(__file__).parent}")
    print(f"  pip install -r OpenManus/requirements_web.txt")
    print(f"  # OR for full OpenManus:")
    print(f"  pip install -r OpenManus/requirements.txt")
    sys.exit(1)
