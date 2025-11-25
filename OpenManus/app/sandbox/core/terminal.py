"""
Sandbox Terminal Core
Provides interfaces for interacting with the Docker sandbox terminal.
"""
import docker
import asyncio
from typing import Dict, Any, Optional
from app.logger import logger
from app.services.terminal_service import get_terminal_service

class SandboxTerminal:
    """
    A wrapper for executing commands in the sandbox.
    
    HYBRID MODE:
    1. Execution: Uses ephemeral 'exec_run' for reliable status codes and output capturing (Agent needs this).
    2. Display: Mirrors the command and output to the 'Shared Terminal' so the Human sees it happening.
    """
    
    def __init__(self, container_name: str = "manus-sandbox"):
        self.client = docker.from_env()
        self.container_name = container_name
        self.terminal_service = get_terminal_service()

    async def execute(self, command: str, working_dir: str = "/workspace", hidden: bool = False) -> Dict[str, Any]:
        """
        Execute a command and return the result.
        Also streams the activity to the frontend terminal.
        """
        try:
            container = self.client.containers.get(self.container_name)
            
            # 1. VISUAL: Type the command in the shared terminal
            # We artificially inject the prompt and command so it looks like user input
            if not hidden:
                prompt_sim = f"\r\n\033[1;32mmanus@sandbox\033[0m:\033[1;34m{working_dir}\033[0m$ {command}\r\n"
                await self.terminal_service.broadcast(prompt_sim)
            
            # 2. ACTUAL EXECUTION: Run properly to get return code
            # We use low-level API to support streaming + exit code retrieval
            exec_create = self.client.api.exec_create(
                container.id,
                cmd=f"bash -c 'cd {working_dir} && {command}'",
                workdir=working_dir,
            )
            exec_id = exec_create['Id']

            stdout_acc = b""
            stderr_acc = b""
            loop = asyncio.get_running_loop()

            def stream_worker():
                nonlocal stdout_acc, stderr_acc
                # stream=True, demux=True returns generator of (stdout, stderr)
                stream = self.client.api.exec_start(exec_id, stream=True, demux=True)
                for out, err in stream:
                    if out:
                        stdout_acc += out
                        if not hidden:
                            text = out.decode('utf-8', errors='replace').replace('\n', '\r\n')
                            asyncio.run_coroutine_threadsafe(
                                self.terminal_service.broadcast(text), loop
                            )
                    if err:
                        stderr_acc += err
                        if not hidden:
                            text = err.decode('utf-8', errors='replace').replace('\n', '\r\n')
                            formatted_err = f"\033[31m{text}\033[0m" # Red color for errors
                            asyncio.run_coroutine_threadsafe(
                                self.terminal_service.broadcast(formatted_err), loop
                            )

            # Run streaming in a separate thread to avoid blocking the event loop
            await asyncio.to_thread(stream_worker)
            
            # Get exit code after stream finishes
            inspect = self.client.api.exec_inspect(exec_id)
            exit_code = inspect['ExitCode']
            
            stdout_str = stdout_acc.decode('utf-8', errors='replace')
            stderr_str = stderr_acc.decode('utf-8', errors='replace')

            return {
                "exit_code": exit_code,
                "output": stdout_str + stderr_str,
                "stdout": stdout_str,
                "stderr": stderr_str,
                "success": exit_code == 0
            }

        except Exception as e:
            logger.error(f"Sandbox execution failed: {e}")
            error_msg = f"\r\nSystem Error: {str(e)}\r\n"
            await self.terminal_service.broadcast(error_msg)
            return {
                "exit_code": -1,
                "output": str(e),
                "success": False
            }

# Maintain backward compatibility if other modules import these
class DockerSession:
    pass

class AsyncDockerizedTerminal(SandboxTerminal):
    """
    Backward compatible wrapper for DockerSandbox.
    Allows DockerSandbox to use the new SandboxTerminal logic while maintaining its interface.
    """
    def __init__(self, container_id: str, work_dir: str = "/workspace", env_vars: dict = None):
        # Use the specific container ID provided by DockerSandbox
        super().__init__(container_name=container_id)
        self.work_dir = work_dir
        self.env_vars = env_vars or {}

    async def init(self):
        """
        Initialize connection. SandboxTerminal connects on demand, 
        but we can verify the container exists here.
        """
        try:
            self.client.containers.get(self.container_name)
        except Exception as e:
            logger.error(f"AsyncDockerizedTerminal init failed: {e}")
            raise

    async def run_command(self, command: str, timeout: int = None):
        """
        Run command and return output string.
        DockerSandbox expects just the output string (stdout+stderr).
        """
        result = await self.execute(command, working_dir=self.work_dir)
        return result["output"]

    async def close(self):
        """Cleanup resources."""
        pass

