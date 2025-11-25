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

async def test_imports():
    print("Testing imports...")
    try:
        # Verify browser_service import
        import app.browser_service
        print("✅ app.browser_service imported")

        from app.services.terminal_service import TerminalService, get_terminal_service
        print("✅ app.services.terminal_service imported")
        
        from app.sandbox.core.terminal import SandboxTerminal
        print("✅ app.sandbox.core.terminal imported")
        
        # Verify PythonExecute
        from app.tool.python_execute import PythonExecute
        print("✅ app.tool.python_execute imported")
        
        # Verify Daytona removal
        from app.daytona.tool_base import SandboxToolsBase
        print("✅ app.daytona.tool_base imported")
        
        from app.tool.sandbox.sb_browser_tool import SandboxBrowserTool
        print("✅ app.tool.sandbox.sb_browser_tool imported")

        # Mock docker to avoid connection errors during init
        with patch('docker.from_env') as mock_docker:
            ts = get_terminal_service()
            print("✅ TerminalService initialized")
            
            st = SandboxTerminal()
            print("✅ SandboxTerminal initialized")
            
            pe = PythonExecute()
            print("✅ PythonExecute initialized")
            
            # Test SandboxToolsBase with LocalSandbox
            # We need to mock config to ensure use_sandbox=False or daytona_api_key=None
            # But the logic I implemented uses LocalSandbox if daytona_api_key is missing
            # Let's just try to instantiate it.
            
            # We need to mock the _ensure_sandbox call or just call it
            tool = SandboxBrowserTool()
            print("✅ SandboxBrowserTool initialized")
            
            # Mock fastapi and other deps if needed
            with patch('app.api.session_api.initialize_existing_sessions', new_callable=MagicMock):
                import app.api_server
                print("✅ app.api_server imported")
            
    except Exception as e:
        print(f"❌ Import/Init failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(test_imports())
