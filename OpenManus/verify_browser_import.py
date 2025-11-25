import sys
import os
import asyncio
from unittest.mock import MagicMock, patch

# Add project root to path
sys.path.insert(0, "/home/thedoc/metagpt/OpenManus")

# Mock missing modules
sys.modules["daytona"] = MagicMock()
sys.modules["volcenginesdkarkruntime"] = MagicMock()
sys.modules["metagpt.provider.ark_api"] = MagicMock()
sys.modules["gitignore_parser"] = MagicMock()
sys.modules["htmlmin"] = MagicMock()

async def test_import():
    print("Testing browser_service import...")
    try:
        import app.browser_service
        print("✅ app.browser_service imported successfully")
        
        # Check if Browser is imported in the module (it won't be exposed in __all__ probably, but we can check if the file runs)
        # Actually, we just want to ensure the module loads without NameError
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(test_import())
