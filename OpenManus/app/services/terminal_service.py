"""
Terminal Service
Centralized manager for the shared Docker terminal.
Handles WebSocket connections, broadcasting, and command execution.
"""
import asyncio
import docker
from typing import List, Optional
from fastapi import WebSocket

from app.logger import logger

class TerminalService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TerminalService, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def __init__(self):
        if self.initialized:
            return
        
        self.active_sockets: List[WebSocket] = []
        self.global_terminal_socket = None  # The raw docker socket
        self.command_lock = asyncio.Lock()
        self.container_name = "manus-sandbox"
        self.client = docker.from_env()
        self.initialized = True

    async def connect_to_container(self):
        """Establish connection to the existing manus-sandbox container"""
        try:
            container = self.client.containers.get(self.container_name)
            if container.status != "running":
                logger.warning(f"Container {self.container_name} is not running.")
                return

            # Start a persistent bash session
            # We use a specific start script if available, or just bash
            exec_cmd = ["/bin/bash"]
            
            # Create the exec instance
            self.global_terminal_socket = container.client.api.exec_create(
                container.id, 
                exec_cmd, 
                stdin=True, 
                tty=True
            )
            
            # Start the socket connection
            self.global_terminal_socket = container.client.api.exec_start(
                self.global_terminal_socket['Id'], 
                detach=False, 
                tty=True, 
                socket=True
            )
            
            logger.info(f"✅ Connected to shared terminal in {self.container_name}")

        except Exception as e:
            logger.error(f"❌ Failed to connect to container terminal: {e}")

    async def broadcast(self, message: str):
        """Send text to all connected frontend clients"""
        if not self.active_sockets:
            return
            
        for socket in self.active_sockets:
            try:
                await socket.send_text(message)
            except Exception as e:
                logger.warning(f"Failed to send to socket: {e}")
                self.active_sockets.remove(socket)

    async def run_command(self, command: str, echo: bool = True):
        """
        Execute a command in the shared terminal.
        
        Args:
            command: The bash command to run
            echo: If True, virtually 'types' the command into the terminal so users see it
        """
        if not self.global_terminal_socket:
            await self.connect_to_container()

        async with self.command_lock:
            if self.global_terminal_socket:
                # Send command to the actual bash stdin
                command_bytes = f"{command}\n".encode('utf-8')
                
                # Use a thread to avoid blocking the event loop during socket send
                await asyncio.to_thread(
                    self.global_terminal_socket._sock.send, 
                    command_bytes
                )
                
                # Give it a moment to process
                await asyncio.sleep(0.05)
            else:
                logger.error("Cannot run command: Terminal socket not connected")

    def add_socket(self, websocket: WebSocket):
        self.active_sockets.append(websocket)

    def remove_socket(self, websocket: WebSocket):
        if websocket in self.active_sockets:
            self.active_sockets.remove(websocket)


# Global Accessor
def get_terminal_service() -> TerminalService:
    return TerminalService()
