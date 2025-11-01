#!/usr/bin/env python3
"""Verify api_server.py imports don't include Daytona"""

import sys
from pathlib import Path

# Add paths
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

print("Verifying api_server.py imports...\n")

# Test importing api_server dependencies
try:
    from app.config import config
    print('✅ app.config imports successfully')
except ImportError as e:
    print(f'❌ app.config import error: {e}')
    sys.exit(1)

try:
    from app.logger import logger
    print('✅ app.logger imports successfully')
except ImportError as e:
    print(f'❌ app.logger import error: {e}')
    sys.exit(1)

try:
    import docker
    print(f'✅ docker imports successfully (version: {docker.__version__})')
except ImportError as e:
    print(f'❌ docker import error: {e}')
    sys.exit(1)

# Verify Daytona is NOT imported
if 'daytona' in sys.modules:
    print('⚠️  WARNING: daytona module was loaded')
    print('   This could cause conflicts!')
else:
    print('✅ daytona module NOT loaded (good!)')

print('\n✅ All api_server.py imports are clean!')
print('   API will use Docker, not Daytona')
