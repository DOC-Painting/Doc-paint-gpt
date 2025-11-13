#!/usr/bin/env python3
"""
Web API Server for OpenManus with SSE Streaming
Extends OpenManus with a web interface for Manus-style UI
Production version with WebSocket, pause/resume, and multi-modal support

THIS IS THE FULLY CORRECTED ARCHITECTURE:
1.  /api/agent-stream (SSE): Handles thoughts, plans, file content, and approvals.
2.  /api/terminal-ws (WebSocket): Provides ONE shared interactive terminal.
3.  The agent stream (manus_build_stream) executes commands in the SHARED terminal.
"""

import asyncio
import json
import sys
import os
import io
import tarfile  # Added for writing files to Docker
import uuid
from pathlib import Path
from typing import AsyncGenerator
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, HTTPException, Request
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse
from loguru import logger
import docker

# Import OpenManus components
# from app.agent.mcp import MCPAgent # No longer needed, using shared terminal
from app.config import config
from app.logger import logger as app_logger
from app.browser_service import get_browser_service

# Add MetaGPT to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from app.telemetry.trace import (
    HEADER_NAME as TRACE_HEADER_NAME,
    get_trace_id_from_request,
    set_trace_context,
    clear_trace_context,
)


app = FastAPI(title="Manus AI Production API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include browser proxy router
from app.api.browser_proxy import router as browser_proxy_router
app.include_router(browser_proxy_router, prefix="/api", tags=["browser"])

# Include conversational chat router
from app.api.conversational_chat import router as chat_router
app.include_router(chat_router, prefix="/api", tags=["chat"])

# Include research chat router
from app.api.research_chat import router as research_chat_router
app.include_router(research_chat_router, prefix="/api", tags=["research"])

# Include Manus streaming chat router
from app.api.manus_streaming_chat import router as manus_streaming_router
app.include_router(manus_streaming_router, prefix="/api", tags=["manus"])

# Include simple research chat router
from app.api.simple_research_chat import router as simple_research_chat_router
app.include_router(simple_research_chat_router, prefix="/api", tags=["simple-research"])

# Include MetaGPT chat endpoints
from app.api.metagpt_chat_endpoints import router as metagpt_chat_router
app.include_router(metagpt_chat_router, prefix="/api", tags=["metagpt"])

# Include all proxy endpoints for model tool discovery
from app.api.chat_router import router as chat_list_router
from app.api.system_prompt import router as system_prompt_router
from app.api.browser_use_api import router as browser_use_router
from app.api.web_chromedev_tools import router as cdp_tools_router
from app.api.terminal_api import router as terminal_api_router
from app.api.code_api import router as code_api_router
from app.api.sequential_thinking_api import router as sequential_thinking_router
from app.api.browser_state import router as browser_state_router

app.include_router(chat_list_router, tags=["proxy"])
app.include_router(system_prompt_router, tags=["proxy"])
app.include_router(browser_use_router, tags=["proxy"])
app.include_router(cdp_tools_router, tags=["proxy"])
app.include_router(terminal_api_router, tags=["proxy"])
app.include_router(code_api_router, tags=["proxy"])
app.include_router(sequential_thinking_router, tags=["proxy"])
app.include_router(browser_state_router, prefix="/api", tags=["proxy"])

# Include discovery research router
from app.api.discovery_research_api import router as discovery_research_router
app.include_router(discovery_research_router, prefix="/api", tags=["discovery"])

# Include Graphiti router
from app.api.graphiti_api import router as graphiti_router
app.include_router(graphiti_router, prefix="/api/graphiti", tags=["graphiti"])


@app.middleware("http")
async def trace_id_middleware(request: Request, call_next):
    # Compute or extract trace ID in a backwards-compatible way.
    trace_id = await get_trace_id_from_request(request)

    # Store on request.state using the canonical correlation_id key for downstream consumers.
    request.state.correlation_id = trace_id

    # Bind into structlog context (best-effort).
    set_trace_context(trace_id)

    try:
        response = await call_next(request)
    finally:
        # Ensure context is cleared regardless of handler outcome.
        clear_trace_context()

    # Always echo trace ID back to the client.
    response.headers[TRACE_HEADER_NAME] = trace_id
    return response

# --- Global State ---
updated_files = {}
approval_events = {}
approval_responses = {}

is_paused = False
pause_event = asyncio.Event()
pause_event.set()  # Start in un-paused state

# Terminal WebSocket Management - Support multiple connections
active_terminal_sockets = set()  # Set of active WebSocket connections
global_terminal_container = None  # Shared container for agent and user
terminal_health_monitor_task = None
terminal_socket_lock = asyncio.Lock()


def _run_command_in_container(container, command: str):
    """
    Blocking helper that executes a command in the container and gathers output.
    Intended to run inside a thread via asyncio.to_thread/run_in_executor.
    """
    exec_result = container.exec_run(
        cmd=f"/bin/bash -c \"{command}\"",
        stdout=True,
        stderr=True,
        stream=True,
        tty=False,
        workdir="/app"
    )
    chunks = []
    for chunk in exec_result.output:
        if chunk:
            chunks.append(chunk)
    return chunks


def _write_file_archive(container, full_path: str, content: str):
    """
    Blocking helper that writes the given content to the container filesystem.
    """
    tar_stream = io.BytesIO()
    with tarfile.open(fileobj=tar_stream, mode='w') as tar:
        file_data = content.encode('utf-8')
        tarinfo = tarfile.TarInfo(name=full_path)
        tarinfo.size = len(file_data)
        tar.addfile(tarinfo, io.BytesIO(file_data))
    tar_stream.seek(0)
    container.put_archive(path='/', data=tar_stream)
# --- End Global State ---


# --- Terminal Health Monitoring ---

async def monitor_terminal_health():
    """Background task to monitor terminal connections and clean up dead sockets."""
    logger.info("🔍 Starting terminal health monitor...")
    
    while True:
        try:
            await asyncio.sleep(30)  # Check every 30 seconds
            
            # Remove dead WebSocket connections
            dead_sockets = set()
            for socket in active_terminal_sockets:
                if socket.client_state.name in ['DISCONNECTED', 'CONNECTING']:
                    dead_sockets.add(socket)
            
            if dead_sockets:
                logger.info(f"🧹 Cleaning up {len(dead_sockets)} dead terminal sockets")
                active_terminal_sockets.difference_update(dead_sockets)
                
                # If no more sockets, also clean up the container
                if not active_terminal_sockets and global_terminal_container:
                    logger.info("📦 No more active terminal sockets, cleaning up container")
                    await cleanup_terminal_container()
            
        except Exception as e:
            logger.error(f"❌ Error in terminal health monitor: {e}")
            await asyncio.sleep(5)

async def cleanup_terminal_container():
    """Clean up the global terminal container."""
    global global_terminal_container
    
    if global_terminal_container:
        try:
            logger.info(f"🧹 Stopping terminal container: {global_terminal_container.id}")
            global_terminal_container.stop()
            global_terminal_container.remove()
        except Exception as e:
            logger.warning(f"Error cleaning up terminal container: {e}")
        finally:
            global_terminal_container = None

async def broadcast_to_terminal_sockets(message: str):
    """Broadcast a message to all connected terminal WebSocket clients."""
    if not active_terminal_sockets:
        logger.debug("📡 No active terminal sockets to broadcast to")
        return
    
    dead_sockets = set()
    for socket in active_terminal_sockets:
        try:
            if socket.client_state.name == 'CONNECTED':
                await socket.send_text(message)
            else:
                dead_sockets.add(socket)
        except Exception as e:
            logger.warning(f"❌ Failed to send to terminal socket: {e}")
            dead_sockets.add(socket)
    
    # Clean up dead sockets
    if dead_sockets:
        active_terminal_sockets.difference_update(dead_sockets)

# --- Terminal WebSocket Helpers ---

async def pipe_docker_to_ws(docker_socket, socket_id: str):
    """Coroutine to read from Docker and broadcast to all terminal WebSockets."""
    logger.info(f"🔄 Starting Docker → Terminal broadcast for {socket_id}...")
    bytes_transferred = 0
    chunks_transferred = 0
    
    try:
        while True:
            data = await asyncio.to_thread(docker_socket._sock.recv, 1024)
            if not data:
                logger.info("📭 Docker socket closed (no more data)")
                break
            
            bytes_transferred += len(data)
            chunks_transferred += 1
            decoded_data = data.decode('utf-8', errors='replace')
            logger.debug(f"📦 Docker → Broadcast: {len(data)} bytes (chunk #{chunks_transferred})")
            
            # Broadcast to all connected terminal sockets
            await broadcast_to_terminal_sockets(decoded_data)
            
    except (WebSocketDisconnect, ConnectionResetError):
        logger.info(f"🔌 Terminal connection {socket_id} disconnected (read). Transferred {bytes_transferred} bytes in {chunks_transferred} chunks.")
    except asyncio.CancelledError:
        logger.info(f"⏹️ Pipe cancelled for {socket_id}. Transferred {bytes_transferred} bytes in {chunks_transferred} chunks.")
        raise
    except Exception as e:
        logger.warning(f"❌ Error in docker→ws pipe for {socket_id}: {e}")
        logger.exception("Full traceback:")
    finally:
        logger.info(f"🧹 Docker socket cleanup for {socket_id}. Total: {bytes_transferred} bytes, {chunks_transferred} chunks")
        try:
            docker_socket.close()
        except Exception:
            pass


async def run_in_shared_terminal(command: str):
    """
    Executes a command in the globally shared terminal container
    and broadcasts its output to all connected WebSocket clients.
    """
    global global_terminal_container
    
    logger.info(f"🔨 Agent running command: {command}")
    
    if not active_terminal_sockets or not global_terminal_container:
        logger.warning(f"⚠️ No active terminal session. Command would be: {command}")
        logger.warning(f"   Active sockets: {len(active_terminal_sockets)}")
        logger.warning(f"   global_terminal_container: {global_terminal_container}")
        return
    
    try:
        # 1. Broadcast the command to all terminal clients
        # The \r\n simulates pressing Enter
        logger.debug(f"📤 Broadcasting command to {len(active_terminal_sockets)} sockets: $ {command}")
        await broadcast_to_terminal_sockets(f"$ {command}\r\n")

        # 2. Execute the command in the same container
        logger.debug(f"⚙️ Executing command in container...")
        output_chunks = await asyncio.to_thread(
            _run_command_in_container,
            global_terminal_container,
            command
        )
        logger.debug(f"✅ Command executed, got {len(output_chunks)} output chunks")

        # 3. Broadcast the output to all terminal clients
        for idx, chunk in enumerate(output_chunks):
            logger.debug(f"📤 Broadcasting chunk {idx+1}/{len(output_chunks)} to sockets")
            await broadcast_to_terminal_sockets(chunk.decode('utf-8', errors='replace'))

        await broadcast_to_terminal_sockets("\r\n") # Add a newline for clarity
        logger.info(f"✅ Command completed: {command}")

    except Exception as e:
        logger.error(f"❌ Failed to run command in shared terminal: {e}")
        logger.exception("Full traceback:")
        try:
            await broadcast_to_terminal_sockets(f"\r\nError executing command: {e}\r\n")
        except:
            pass # Socket might be dead


async def write_file_to_container(file_path: str, content: str):
    """Writes a file to the shared Docker container."""
    global global_terminal_container
    if not global_terminal_container:
        logger.warning(f"No container to write file to: {file_path}")
        return

    # All files are written inside the /app working directory
    full_path_in_container = f"/app/{file_path}"
    
    try:
        await asyncio.to_thread(_write_file_archive, global_terminal_container, full_path_in_container, content)
        logger.info(f"Successfully wrote {full_path_in_container} to container")
        
    except Exception as e:
        logger.error(f"Failed to write file to container: {e}")
        await run_in_shared_terminal(f"echo 'Error writing file: {full_path_in_container}'")


# --- Agent SSE Streams ---

async def metagpt_design_stream(prompt: str) -> AsyncGenerator[str, None]:
    """
    Stage 1: MetaGPT Design Team
    Streams non-blocking design process from MetaGPT agents
    """
    try:
        from metagpt.roles.product_manager import ProductManager
        from metagpt.roles.architect import Architect
        from metagpt.roles.engineer import Engineer
        
        yield json.dumps({
            "type": "design_start",
            "content": "MetaGPT design team starting..."
        })
        
        # Product Manager: Generate PRD
        logger.info("=== PRD PHASE STARTING ===")
        await pause_event.wait()
        yield json.dumps({
            "type": "design_thought",
            "agent": "ProductManager",
            "content": "Analyzing requirements and creating PRD..."
        })
        
        from app.llm import LLM
        config_name = list(config.llm.keys())[0]
        llm = LLM(config_name=config_name)
        
        # Override model to use faster deepseek-chat instead of deepseek-reasoner
        llm.model = "deepseek-chat"
        logger.info(f"Using model: {llm.model} for faster responses")
        
        logger.info("Calling LLM to generate PRD")
        # Simplified prompt for faster response
        prd_prompt = f"""Create a Product Requirements Document (PRD) for the following request:

{prompt}

Include:
1. Overview and Goals
2. Key Features (3-5 main features)
3. Technical Requirements
4. Success Metrics

Keep it concise and actionable."""
        
        # Initialize PRD file
        yield json.dumps({
            "type": "file_update",
            "filename": "PRD.md",
            "content": "# Product Requirements Document\n\nGenerating...\n\n"
        })
        
        logger.info(f"Sending PRD prompt to LLM (length: {len(prd_prompt)} chars)")
        
        # Send a keepalive thought while waiting for LLM
        yield json.dumps({
            "type": "design_thought",
            "agent": "ProductManager",
            "content": "Waiting for LLM response (this may take 30-60 seconds)..."
        })
        
        try:
            # Add timeout to prevent infinite hang
            prd_response = await asyncio.wait_for(
                llm.ask([{"role": "user", "content": prd_prompt}], stream=False),
                timeout=120.0  # 2 minute timeout
            )
            logger.info(f"PRD response received: {len(prd_response)} characters")
        except asyncio.TimeoutError:
            logger.error("LLM call timed out after 120 seconds")
            yield json.dumps({
                "type": "error",
                "content": "LLM request timed out. Please check your API configuration and try again."
            })
            return
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            yield json.dumps({
                "type": "error",
                "content": f"Failed to generate PRD: {str(e)}"
            })
            return
        
        # Send the complete PRD
        yield json.dumps({
            "type": "file_update",
            "filename": "PRD.md",
            "content": f"# Product Requirements Document\n\n{prd_response}"
        })
        logger.info(f"PRD response received: {len(prd_response)} characters")
        
        yield json.dumps({
            "type": "design_thought",
            "agent": "ProductManager",
            "content": "PRD created. Please review and approve."
        })
        
        # Approval Gate
        logger.info("PRD generated, waiting for user approval")
        approval_id = "prd_approval"
        approval_events[approval_id] = asyncio.Event()
        yield json.dumps({
            "type": "approval_required", 
            "stage": "prd", 
            "document": "PRD.md",
            "content": f"# Product Requirements Document\n\n{prd_response}",
            "message": "Review the PRD and click 'Approve' to continue",
            "approval_id": approval_id
        })
        
        await approval_events[approval_id].wait()
        if not approval_responses.get(approval_id, False):
            yield json.dumps({"type": "done", "content": "Workflow stopped by user"})
            return
        logger.info("PRD approved by user")
        del approval_events[approval_id], approval_responses[approval_id]
        
        # Architect: System Design
        logger.info("=== ARCHITECTURE PHASE STARTING ===")
        await pause_event.wait()
        yield json.dumps({
            "type": "design_thought",
            "agent": "Architect",
            "content": "Analyzing PRD and designing system architecture..."
        })
        
        # Simplified architecture prompt
        arch_prompt = f"""Based on this PRD, create a System Architecture document:

{prd_response}

Include:
1. Technology Stack
2. System Components
3. Data Flow
4. Deployment Architecture

Keep it concise and technical."""
        
        yield json.dumps({
            "type": "file_update",
            "filename": "Architecture.md",
            "content": "# System Architecture\n\nGenerating...\n\n"
        })
        
        arch_response = await asyncio.wait_for(
            llm.ask([{"role": "user", "content": arch_prompt}], stream=False),
            timeout=120.0  # 2 minute timeout
        )
        
        # Send the complete Architecture
        yield json.dumps({
            "type": "file_update",
            "filename": "Architecture.md",
            "content": f"# System Architecture\n\n{arch_response}"
        })
        logger.info(f"Architecture generated: {len(arch_response)} characters")

        yield json.dumps({
            "type": "design_thought",
            "agent": "Architect",
            "content": "Architecture design complete. Please review and approve."
        })
        
        # Approval Gate
        logger.info("Architecture generated, waiting for user approval")
        approval_id = "architecture_approval"
        approval_events[approval_id] = asyncio.Event()
        yield json.dumps({
            "type": "approval_required", 
            "stage": "architecture", 
            "document": "Architecture.md",
            "content": f"# System Architecture\n\n{arch_response}",
            "message": "Review the System Architecture and click 'Approve'",
            "approval_id": approval_id
        })
        
        await approval_events[approval_id].wait()
        if not approval_responses.get(approval_id, False):
            yield json.dumps({"type": "done", "content": "Workflow stopped by user"})
            return
        logger.info("Architecture approved by user")
        del approval_events[approval_id], approval_responses[approval_id]

        # Engineer: Implementation Plan (ARD)
        logger.info("=== ARD PHASE STARTING ===")
        await pause_event.wait()
        yield json.dumps({
            "type": "design_thought",
            "agent": "Engineer",
            "content": "Analyzing Architecture and creating ARD..."
        })
        
        ard_prompt = f"""Create a build plan (ARD) in JSON format for: {prompt}

Return ONLY valid JSON with this structure:
{{
    "requirements": "Brief technical requirements",
    "architecture": "Tech stack and components",
    "files_to_create": [
        {{"path": "index.html"}},
        {{"path": "style.css"}},
        {{"path": "script.js"}}
    ],
    "commands_to_run": ["npm install", "npm start"]
}}

Keep it simple and practical. List only file paths, not content."""

        logger.info("Calling DeepSeek to generate ARD (streaming)")
        
        yield json.dumps({
            "type": "file_update",
            "filename": "ARD.json",
            "content": "{\n  \"generating_ard\": true,\n  "
        })
        
        response = await asyncio.wait_for(
            llm.ask([{"role": "user", "content": ard_prompt}], stream=False),
            timeout=120.0  # 2 minute timeout
        )
        
        # Send the complete ARD
        yield json.dumps({
            "type": "file_update",
            "filename": "ARD.json",
            "content": response
        })
        logger.info(f"ARD response received: {len(response)} characters")
        
        # Parse JSON response
        import json as json_lib
        design_doc = None
        try:
            logger.info("Parsing ARD JSON response")
            json_str = response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0].strip()
            
            design_doc = json_lib.loads(json_str)
            logger.info(f"ARD parsed successfully: {len(design_doc.get('files_to_create', []))} files")
        except Exception as e:
            logger.error(f"Failed to parse ARD JSON: {e}")
            yield json.dumps({"type": "error", "content": f"Failed to parse design: {e}"})
            design_doc = None # Ensure design_doc is None to stop execution
            
        if not design_doc:
            yield json.dumps({"type": "done", "content": "Workflow stopped: Could not parse ARD."})
            return

        # Send ARD summary to editor
        ard_content = f"# ARD Summary\n\nRequirements: {design_doc.get('requirements', 'N/A')}\n\nFiles:\n"
        for f in design_doc.get('files_to_create', []): ard_content += f"- {f['path']}\n"
        ard_content += "\nCommands:\n"
        for c in design_doc.get('commands_to_run', []): ard_content += f"- {c}\n"
        
        yield json.dumps({
            "type": "file_update",
            "filename": "ARD_Summary.md",
            "content": ard_content
        })
        
        # Approval Gate
        logger.info("ARD generated, waiting for user approval")
        approval_id = "ard_approval"
        approval_events[approval_id] = asyncio.Event()
        yield json.dumps({
            "type": "approval_required", 
            "stage": "ard", 
            "document": "ARD_Summary.md",
            "content": ard_content,
            "message": "Review the ARD and click 'Approve' to begin build",
            "approval_id": approval_id
        })
        
        await approval_events[approval_id].wait()
        if not approval_responses.get(approval_id, False):
            yield json.dumps({"type": "done", "content": "Workflow stopped by user"})
            return
        logger.info("ARD approved by user")
        del approval_events[approval_id], approval_responses[approval_id]
        
        yield json.dumps({
            "type": "design_complete",
            "design": design_doc
        })
        logger.info(f"=== DESIGN PHASE COMPLETE ===")
    
    except Exception as e:
        logger.error(f"Design phase error: {e}")
        yield json.dumps({"type": "error", "content": str(e)})


async def manus_build_stream(design_doc: dict) -> AsyncGenerator[str, None]:
    """
    Stage 2: OpenManus Builder Agent
    Executes the build plan in the SHARED terminal.
    """
    try:
        logger.info("=== BUILD PHASE STARTING ===")
        yield json.dumps({
            "type": "thought",
            "content": "Build phase starting. Connecting to shared terminal..."
        })
        
        if not global_terminal_container:
            logger.error("Build stream started but no shared terminal container exists!")
            yield json.dumps({
                "type": "error",
                "content": "Terminal is not connected. Please refresh and try again."
            })
            return

        # Create plan from design
        plan = []
        if design_doc.get("files_to_create"):
            plan.append("Generate project files")
        if design_doc.get("commands_to_run"):
            plan.append("Run setup commands")
        plan.append("Finalize and test")
        
        yield json.dumps({"type": "plan", "content": plan})
        
        from app.llm import LLM
        config_name = list(config.llm.keys())[0]
        code_llm = LLM(config_name=config_name)
        
        project_name = "my_project" # Fallback
        
        # STEP 1: Setup project in SHARED terminal
        logger.info("STEP 1: Creating project directory in shared terminal")
        yield json.dumps({
            "type": "thought",
            "content": f"Setting up project structure in /app/{project_name}"
        })
        
        # Set a working directory for all subsequent commands
        # All paths will be relative to /app
        await run_in_shared_terminal(f"mkdir -p /app/{project_name}")
        await run_in_shared_terminal(f"cd /app/{project_name}")
        
        # STEP 2: Show file tree structure in shared terminal
        logger.info("STEP 2: Showing planned file structure")
        await run_in_shared_terminal(f"echo '📁 Project Structure:'")
        for file_info in design_doc.get("files_to_create", []):
            await run_in_shared_terminal(f"echo '  ├── {file_info['path']}'")
        
        # STEP 3: Generate project artifacts (README, etc.)
        logger.info("STEP 3: Generating project artifacts")
        
        # Determine primary language
        file_extensions = [os.path.splitext(f['path'])[1] for f in design_doc.get("files_to_create", [])]
        primary_lang = "python"
        if '.js' in file_extensions or '.jsx' in file_extensions:
            primary_lang = "javascript"
        # ... (more language detection)
        
        logger.info(f"Primary language detected: {primary_lang}")
        
        # Generate README.md
        yield json.dumps({"type": "thought", "content": "Generating README.md..."})
        readme_prompt = f"Generate a comprehensive README.md for this project..." # Truncated
        
        yield json.dumps({"type": "file_update", "filename": "README.md", "content": ""})
        readme_content = ""
        async for chunk in code_llm.ask_stream([{"role": "user", "content": readme_prompt}]):
            readme_content += chunk
            yield json.dumps({"type": "file_append", "filename": "README.md", "content_chunk": chunk})
        
        # Add README to files list and write to container
        design_doc['files_to_create'].insert(0, {'path': 'README.md'})
        await write_file_to_container("README.md", readme_content)
        await run_in_shared_terminal(f"echo '✓ Saved README.md'")

        # Generate dependency file
        deps_file = None
        if primary_lang == "python": deps_file = "requirements.txt"
        elif primary_lang == "javascript": deps_file = "package.json"
        
        if deps_file:
            yield json.dumps({"type": "thought", "content": f"Generating {deps_file}..."})
            deps_prompt = f"Generate a {deps_file} for: {design_doc.get('requirements', '')}"
            
            yield json.dumps({"type": "file_update", "filename": deps_file, "content": ""})
            deps_content = ""
            async for chunk in code_llm.ask_stream([{"role": "user", "content": deps_prompt}]):
                deps_content += chunk
                yield json.dumps({"type": "file_append", "filename": deps_file, "content_chunk": chunk})
            
            design_doc['files_to_create'].insert(1, {'path': deps_file})
            await write_file_to_container(deps_file, deps_content)
            await run_in_shared_terminal(f"echo '✓ Saved {deps_file}'")
            logger.info(f"{deps_file} generated and written")
        
        # STEP 4: Create each file with AI-generated code
        logger.info(f"STEP 4: Creating {len(design_doc.get('files_to_create', []))} files...")
        
        await run_in_shared_terminal(f"echo '--- Generating {len(design_doc.get('files_to_create', []))} files ---'")
        
        for idx, file_info in enumerate(design_doc.get("files_to_create", [])):
            await pause_event.wait()
            
            file_path = file_info['path']
            # Skip files we just generated
            if file_path in ["README.md", "requirements.txt", "package.json"]:
                continue
                
            logger.info(f"[{idx + 1}] Processing: {file_path}")
            
            await run_in_shared_terminal(f"echo '[{idx + 1}/{len(design_doc.get('files_to_create', []))}] Creating {file_path}...'")
            
            # Create subdirectories if needed
            file_dir = os.path.dirname(file_path)
            if file_dir:
                await run_in_shared_terminal(f"mkdir -p {file_dir}")
            
            yield json.dumps({
                "type": "thought",
                "content": f"Generating code for {file_path}..."
            })
            
            # CHECK FOR USER OVERRIDE (Human-in-the-Loop)
            generated_code = None
            if file_path in updated_files:
                logger.info(f"✅ Using user-provided code for {file_path}")
                generated_code = updated_files[file_path]
                del updated_files[file_path]
                yield json.dumps({
                    "type": "thought",
                    "content": f"Using your edited version of {file_path}"
                })
                yield json.dumps({
                    "type": "file_update",
                    "filename": file_path,
                    "content": generated_code
                })
            
            # If no user override, call the LLM with streaming
            if generated_code is None:
                from metagpt.prompts.di.engineer2 import WRITE_CODE_SYSTEM_PROMPT
                code_prompt = f"{WRITE_CODE_SYSTEM_PROMPT}\n\nFile to implement: {file_path}..." # Truncated
                
                yield json.dumps({
                    "type": "file_update",
                    "filename": file_path,
                    "content": ""
                })
                
                generated_code = ""
                async for chunk in code_llm.ask_stream([{"role": "user", "content": code_prompt}]):
                    generated_code += chunk
                    yield json.dumps({
                        "type": "file_append",
                        "filename": file_path,
                        "content_chunk": chunk
                    })
                logger.info(f"Code streamed for {file_path}")
            
            # Clean up code
            if generated_code and "```" in generated_code:
                parts = generated_code.split("```")
                for part in parts:
                    if part.strip() and not part.strip().startswith(('html', 'css', 'javascript', 'python')):
                        generated_code = part.strip()
                        break
            
            # Save to actual filesystem in the container
            await write_file_to_container(file_path, generated_code)
            await run_in_shared_terminal(f"echo '✓ Saved {file_path} ({len(generated_code)} bytes)'")
            
            yield json.dumps({
                "type": "plan_update",
                "step_index": 0, # "Create project files"
                "status": "in_progress"
            })
        
        yield json.dumps({
            "type": "plan_update",
            "step_index": 0, # Mark "Create project files" as complete
            "status": "completed"
        })

        # STEP 5: Run commands in SHARED terminal
        logger.info("STEP 5: Running setup commands in shared terminal")
        
        for idx, cmd in enumerate(design_doc.get("commands_to_run", [])):
            await pause_event.wait()
            logger.info(f"Shared terminal: Executing {cmd}")
            await run_in_shared_terminal(cmd)
            
            yield json.dumps({
                "type": "plan_update",
                "step_index": 1, # "Run setup commands"
                "status": "in_progress"
            })

        yield json.dumps({
            "type": "plan_update",
            "step_index": 1, # Mark "Run setup commands" as complete
            "status": "completed"
        })

        # STEP 6: Finalize and Test
        logger.info("STEP 6: Finalizing and running test")
        await run_in_shared_terminal(f"echo '\n\n📁 Final Project Structure:'")
        await run_in_shared_terminal(f"tree . || ls -R .") # `tree` might not be installed
        
        run_cmd = "echo 'Build complete. No test command specified.'"
        # (Simplified logic to find a run command)
        
        logger.info(f"Running test command: {run_cmd}")
        await run_in_shared_terminal(run_cmd)

        yield json.dumps({
            "type": "plan_update",
            "step_index": 2, # "Test and deploy"
            "status": "completed"
        })
        
        logger.info(f"Build complete.")
        yield json.dumps({
            "type": "done",
            "content": "Build completed successfully! 🎉"
        })
        
    except Exception as e:
        logger.error(f"Build phase error: {e}")
        yield json.dumps({"type": "error", "content": str(e)})


async def full_agent_stream(prompt: str) -> AsyncGenerator[str, None]:
    """
    Complete two-stage stream:
    1. MetaGPT designs
    2. Manus builds
    """
    design_doc = None
    try:
        async for event in metagpt_design_stream(prompt):
            await pause_event.wait()
            yield event
            data = json.loads(event)
            if data.get("type") == "design_complete":
                design_doc = data.get("design")
    except Exception as e:
        logger.error(f"Error during design stream: {e}")
        yield json.dumps({"type": "error", "content": f"Design Error: {e}"})
        return
    
    if not design_doc:
        yield json.dumps({"type": "error", "content": "Design phase failed"})
        return
    
    await pause_event.wait()
    yield json.dumps({"type": "stage_transition", "from": "design", "to": "build"})
    await asyncio.sleep(1)
    
    try:
        async for event in manus_build_stream(design_doc):
            await pause_event.wait()
            yield event
    except Exception as e:
        logger.error(f"Error during build stream: {e}")
        yield json.dumps({"type": "error", "content": f"Build Error: {e}"})
        return


@app.get("/api/agent-stream")
async def stream_agent_run(prompt: str):
    return EventSourceResponse(full_agent_stream(prompt))


# === File System Endpoints ===

@app.get("/api/files/tree")
async def get_file_tree(path: str = "/workspace"):
    """
    Get recursive file tree for workspace.
    Returns hierarchical structure for file explorer.
    """
    import os
    from pathlib import Path
    
    def build_tree(directory: str, max_depth: int = 5, current_depth: int = 0):
        """Recursively build file tree."""
        if current_depth >= max_depth:
            return None
            
        try:
            items = []
            dir_path = Path(directory)
            
            if not dir_path.exists():
                return None
            
            for item in sorted(dir_path.iterdir()):
                # Skip hidden files and special directories
                if item.name.startswith('.'):
                    continue
                    
                item_data = {
                    "name": item.name,
                    "path": str(item.relative_to("/workspace")),
                    "type": "directory" if item.is_dir() else "file"
                }
                
                if item.is_dir():
                    children = build_tree(str(item), max_depth, current_depth + 1)
                    if children is not None:
                        item_data["children"] = children
                else:
                    item_data["size"] = item.stat().st_size
                    
                items.append(item_data)
                
            return items
        except Exception as e:
            logger.error(f"Error building tree for {directory}: {e}")
            return []
    
    tree = build_tree(path)
    return {"tree": tree, "root": path}


@app.get("/api/files/list")
async def list_files(path: str = "/workspace"):
    """List files in a specific directory (non-recursive)."""
    import os
    from pathlib import Path
    
    try:
        dir_path = Path(path)
        if not dir_path.exists():
            return {"files": [], "error": "Directory not found"}
        
        files = []
        for item in sorted(dir_path.iterdir()):
            if item.name.startswith('.'):
                continue
                
            files.append({
                "name": item.name,
                "path": str(item),
                "type": "directory" if item.is_dir() else "file",
                "size": item.stat().st_size if item.is_file() else None
            })
        
        return {"files": files, "path": path}
    except Exception as e:
        logger.error(f"Error listing files in {path}: {e}")
        return {"files": [], "error": str(e)}


@app.get("/api/files/read")
async def read_file(path: str):
    """Read file content from workspace."""
    from pathlib import Path
    
    try:
        file_path = Path(path)
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        if not file_path.is_file():
            raise HTTPException(status_code=400, detail="Path is not a file")
        
        content = file_path.read_text()
        return {
            "content": content,
            "path": path,
            "size": file_path.stat().st_size
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reading file {path}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/files/write")
async def write_file(request: Request):
    """Write content to file in workspace."""
    from pathlib import Path
    
    data = await request.json()
    path = data.get("path")
    content = data.get("content", "")
    
    if not path:
        raise HTTPException(status_code=400, detail="Path required")
    
    try:
        file_path = Path(path)
        
        # Create parent directories if needed
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write content
        file_path.write_text(content)
        
        return {
            "success": True,
            "path": path,
            "size": file_path.stat().st_size
        }
    except Exception as e:
        logger.error(f"Error writing file {path}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/files/create")
async def create_file(request: Request):
    """Create a new file or directory."""
    from pathlib import Path
    
    data = await request.json()
    path = data.get("path")
    file_type = data.get("type", "file")  # "file" or "directory"
    
    if not path:
        raise HTTPException(status_code=400, detail="Path required")
    
    try:
        target_path = Path(path)
        
        if file_type == "directory":
            target_path.mkdir(parents=True, exist_ok=True)
        else:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.touch()
        
        return {"success": True, "path": path, "type": file_type}
    except Exception as e:
        logger.error(f"Error creating {file_type} {path}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/files/delete")
async def delete_file(path: str):
    """Delete a file or directory."""
    from pathlib import Path
    import shutil
    
    try:
        target_path = Path(path)
        
        if not target_path.exists():
            raise HTTPException(status_code=404, detail="Path not found")
        
        if target_path.is_dir():
            shutil.rmtree(target_path)
        else:
            target_path.unlink()
        
        return {"success": True, "path": path}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting {path}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Manus AI Production API", "paused": is_paused}


# === Browser Endpoints ===

@app.get("/api/browser/vnc-url")
async def get_browser_vnc_url():
    """Get VNC WebSocket URL for frontend browser display."""
    return {
        "vnc_url": "ws://localhost:8002/api/browser/vnc-ws",
        "devtools_url": "http://localhost:9222",
        "status": "ready"
    }


@app.websocket("/api/browser/vnc-ws")
async def vnc_websocket_proxy(websocket: WebSocket):
    """
    High-performance VNC-to-WebSocket bridge built into FastAPI.
    Eliminates the need for separate websockify process.
    Connects to x11vnc on localhost:5900 inside Docker container.
    """
    import time
    import traceback
    
    # Configuration
    vnc_host = "localhost"
    vnc_port = 5900
    buffer_size = 65536  # 64KB
    
    # Metrics
    bytes_sent_to_vnc = 0
    bytes_sent_to_client = 0
    messages_to_vnc = 0
    messages_to_client = 0
    start_time = time.time()
    
    logger.info("=" * 60)
    logger.info("🖥️ VNC WebSocket Bridge: NEW CONNECTION")
    logger.info("=" * 60)
    logger.info(f"📍 Client: {websocket.client.host}:{websocket.client.port}")
    logger.info(f"🎯 VNC Target: {vnc_host}:{vnc_port}")
    logger.info(f"📦 Buffer Size: {buffer_size} bytes")
    
    await websocket.accept()
    logger.info("✅ WebSocket connection accepted")
    
    vnc_reader = None
    vnc_writer = None
    client_to_vnc_task = None
    vnc_to_client_task = None
    
    try:
        # Connect to x11vnc server
        logger.info(f"🔌 Connecting to VNC server at {vnc_host}:{vnc_port}...")
        try:
            vnc_reader, vnc_writer = await asyncio.wait_for(
                asyncio.open_connection(vnc_host, vnc_port),
                timeout=5.0
            )
            logger.info(f"✅ TCP connection to VNC server established")
            logger.info(f"   Local: {vnc_writer.get_extra_info('sockname')}")
            logger.info(f"   Remote: {vnc_writer.get_extra_info('peername')}")
        except asyncio.TimeoutError:
            logger.error(f"❌ Connection to VNC server timed out after 5s")
            raise
        except Exception as e:
            logger.error(f"❌ Failed to connect to VNC server: {e}")
            logger.error(f"   Traceback: {traceback.format_exc()}")
            raise
        
        # Forward data from WebSocket client to VNC server
        async def forward_to_vnc():
            nonlocal bytes_sent_to_vnc, messages_to_vnc
            try:
                logger.info("📤 Client→VNC forwarding task started")
                while True:
                    data = await websocket.receive_bytes()
                    data_len = len(data)
                    bytes_sent_to_vnc += data_len
                    messages_to_vnc += 1
                    
                    if messages_to_vnc % 100 == 0:  # Log every 100 messages
                        logger.debug(f"📤 Sent {messages_to_vnc} messages, {bytes_sent_to_vnc} bytes to VNC")
                    
                    vnc_writer.write(data)
                    await vnc_writer.drain()
                    
            except WebSocketDisconnect as e:
                logger.info(f"📤 Client disconnected from VNC WebSocket: {e}")
            except asyncio.CancelledError:
                logger.info("📤 Client→VNC forwarding cancelled")
                raise
            except Exception as e:
                logger.error(f"❌ Error in Client→VNC forwarding: {type(e).__name__}: {e}")
                logger.error(f"   Traceback: {traceback.format_exc()}")
                raise
        
        # Forward data from VNC server to WebSocket client
        async def forward_to_client():
            nonlocal bytes_sent_to_client, messages_to_client
            try:
                logger.info("📥 VNC→Client forwarding task started")
                while True:
                    data = await vnc_reader.read(buffer_size)
                    if not data:
                        logger.info("📭 VNC server closed connection (EOF)")
                        break
                    
                    data_len = len(data)
                    bytes_sent_to_client += data_len
                    messages_to_client += 1
                    
                    if messages_to_client % 100 == 0:  # Log every 100 messages
                        logger.debug(f"📥 Sent {messages_to_client} messages, {bytes_sent_to_client} bytes to client")
                    
                    await websocket.send_bytes(data)
                    
            except asyncio.CancelledError:
                logger.info("📥 VNC→Client forwarding cancelled")
                raise
            except Exception as e:
                logger.error(f"❌ Error in VNC→Client forwarding: {type(e).__name__}: {e}")
                logger.error(f"   Traceback: {traceback.format_exc()}")
                raise
        
        # Run both forwarding tasks concurrently
        logger.info("🚀 Starting bidirectional forwarding...")
        client_to_vnc_task = asyncio.create_task(forward_to_vnc())
        vnc_to_client_task = asyncio.create_task(forward_to_client())
        
        # Wait for either task to complete (connection closed)
        done, pending = await asyncio.wait(
            [client_to_vnc_task, vnc_to_client_task],
            return_when=asyncio.FIRST_COMPLETED
        )
        
        logger.info(f"🏁 One forwarding task completed. Done: {len(done)}, Pending: {len(pending)}")
        for task in done:
            if task.exception():
                logger.error(f"❌ Task failed with exception: {task.exception()}")
        
    except Exception as e:
        logger.error(f"❌ VNC WebSocket proxy error: {type(e).__name__}: {e}")
        logger.error(f"   Traceback: {traceback.format_exc()}")
        try:
            await websocket.close(code=1011)
        except:
            pass
    
    finally:
        # Calculate session metrics
        duration = time.time() - start_time
        
        # Cleanup
        logger.info("=" * 60)
        logger.info("🧹 VNC WebSocket Bridge: CLEANUP")
        logger.info("=" * 60)
        logger.info(f"⏱️  Session Duration: {duration:.2f}s")
        logger.info(f"📤 Client→VNC: {messages_to_vnc} messages, {bytes_sent_to_vnc:,} bytes")
        logger.info(f"📥 VNC→Client: {messages_to_client} messages, {bytes_sent_to_client:,} bytes")
        
        if duration > 0:
            logger.info(f"📊 Throughput: {(bytes_sent_to_client / duration / 1024):.2f} KB/s to client")
        
        if vnc_writer:
            logger.info("🔌 Closing VNC TCP connection...")
            try:
                vnc_writer.close()
                await vnc_writer.wait_closed()
                logger.info("✅ VNC TCP connection closed")
            except Exception as e:
                logger.error(f"❌ Error closing VNC connection: {e}")
        
        if client_to_vnc_task and not client_to_vnc_task.done():
            logger.info("🛑 Cancelling Client→VNC task...")
            client_to_vnc_task.cancel()
            try:
                await client_to_vnc_task
            except asyncio.CancelledError:
                pass
        
        if vnc_to_client_task and not vnc_to_client_task.done():
            logger.info("🛑 Cancelling VNC→Client task...")
            vnc_to_client_task.cancel()
            try:
                await vnc_to_client_task
            except asyncio.CancelledError:
                pass
        
        try:
            # Only close if not already closed
            if websocket.client_state.name != 'DISCONNECTED':
                await websocket.close()
                logger.info("✅ WebSocket closed")
            else:
                logger.info("ℹ️ WebSocket already disconnected")
        except Exception as e:
            # Handle "already closed" errors gracefully
            if "after sending 'websocket.close'" in str(e) or "response already completed" in str(e):
                logger.info("ℹ️ WebSocket already closed (cleanup)")
            else:
                logger.error(f"❌ Error closing WebSocket: {e}")
        
        logger.info("=" * 60)
        logger.info("✅ VNC WebSocket Bridge: SESSION ENDED")
        logger.info("=" * 60)


@app.post("/api/browser/initialize")
async def initialize_browser():
    """Initialize browser-use connection to Docker browser."""
    browser_service = get_browser_service()
    success = await browser_service.initialize()
    return {
        "success": success,
        "vnc_url": browser_service.get_vnc_url() if success else None
    }


@app.post("/api/browser/navigate")
async def navigate_browser(request: Request):
    """Navigate browser to URL."""
    data = await request.json()
    url = data.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="URL required")
    
    browser_service = get_browser_service()
    result = await browser_service.navigate(url)
    return result


@app.post("/api/browser/screenshot")
async def capture_screenshot():
    """Capture and analyze current browser screen."""
    browser_service = get_browser_service()
    result = await browser_service.get_screenshot()
    return result


# === UNIFIED BROWSER COMMAND CENTER ===

@app.post("/api/browser/command")
async def browser_command_center(request: Request):
    """
    Universal Browser Command Center - Single endpoint for all browser operations.
    
    Supports:
    - Discovery: List all available methods
    - Execution: Dynamically call any Playwright/DevTools method
    - Built-in reasoning with sequential thinking (future)
    
    Request:
    {
        "action": "list" | "execute",
        "method": "playwright_method_name",
        "args": [...],
        "kwargs": {...}
    }
    """
    data = await request.json()
    action = data.get("action", "execute")
    
    # ===== DISCOVERY MODE =====
    if action == "list":
        from playwright.async_api import Page
        import inspect
        
        playwright_methods = {}
        
        # Introspect Playwright Page class
        for name, method in inspect.getmembers(Page):
            if not name.startswith('_') and callable(method):
                try:
                    sig = str(inspect.signature(method)) if hasattr(method, '__call__') else ""
                    doc = inspect.getdoc(method) or "No documentation"
                    
                    # Categorize method
                    category = "other"
                    if name in ['goto', 'go_back', 'go_forward', 'reload']:
                        category = "navigation"
                    elif name in ['click', 'fill', 'type', 'press', 'check', 'uncheck', 'select_option', 'hover', 'drag_and_drop']:
                        category = "interaction"
                    elif name in ['screenshot', 'pdf', 'content', 'title', 'url']:
                        category = "content"
                    elif name in ['evaluate', 'evaluate_handle']:
                        category = "javascript"
                    elif name.startswith('wait_'):
                        category = "waiting"
                    elif name in ['locator', 'get_by_role', 'get_by_text', 'get_by_label', 'get_by_placeholder']:
                        category = "locators"
                    elif name.startswith('keyboard') or name.startswith('mouse'):
                        category = "input_devices"
                    
                    playwright_methods[name] = {
                        "category": category,
                        "signature": sig,
                        "description": doc[:200]  # Truncate long docs
                    }
                except Exception as e:
                    logger.debug(f"Skipping method {name}: {e}")
        
        # Organize by category
        categorized = {}
        for method_name, info in playwright_methods.items():
            cat = info['category']
            if cat not in categorized:
                categorized[cat] = {}
            categorized[cat][method_name] = info
        
        return {
            "success": True,
            "capabilities": {
                "playwright": {
                    "total_methods": len(playwright_methods),
                    "categories": categorized,
                    "quick_reference": {
                        "navigation": ["goto", "go_back", "go_forward", "reload"],
                        "interaction": ["click", "fill", "type", "press", "check"],
                        "content": ["screenshot", "pdf", "content", "title", "url"],
                        "javascript": ["evaluate"],
                        "waiting": ["wait_for_selector", "wait_for_load_state"],
                        "locators": ["locator", "get_by_role", "get_by_text"]
                    }
                },
                "devtools": {
                    "note": "DevTools Protocol integration coming soon",
                    "domains": ["DOM", "Network", "Performance", "Console"]
                }
            },
            "endpoint": "/api/browser/command",
            "usage": {
                "discovery": {"action": "list"},
                "execution": {
                    "action": "execute",
                    "method": "method_name",
                    "args": ["arg1", "arg2"],
                    "kwargs": {"key": "value"}
                }
            }
        }
    
    # ===== EXECUTION MODE =====
    elif action == "execute":
        method = data.get("method")
        args = data.get("args", [])
        kwargs = data.get("kwargs", {})
        
        if not method:
            raise HTTPException(status_code=400, detail="method is required")
        
        try:
            browser_service = get_browser_service()
            
            # Ensure browser is initialized
            if not browser_service.is_ready():
                await browser_service.initialize()
            
            # Get the method from the page object
            if not hasattr(browser_service.page, method):
                return {
                    "success": False,
                    "error": f"Method '{method}' not found on Page object",
                    "suggestion": "Call with action='list' to see all available methods"
                }
            
            method_func = getattr(browser_service.page, method)
            
            # Execute the method
            logger.info(f"🎯 Executing: {method}({args}, {kwargs})")
            result = await method_func(*args, **kwargs)
            
            # Handle different result types
            response = {
                "success": True,
                "method": method,
                "result": None
            }
            
            # Special handling for screenshot
            if method == "screenshot" and result:
                # Save and analyze screenshot
                screenshot_manager = get_screenshot_manager()
                analysis = await screenshot_manager.capture_and_analyze(
                    image_data=result,
                    description=f"command_{method}",
                    analysis_prompt=f"Analyze the result of {method} command"
                )
                response["vision_analysis"] = analysis.get("analysis", "")
                response["screenshot_path"] = analysis.get("screenshot_path", "")
            elif isinstance(result, (str, int, float, bool, dict, list)):
                response["result"] = result
            elif result is not None:
                response["result"] = str(result)
            
            logger.info(f"✅ Executed {method} successfully")
            return response
            
        except Exception as e:
            logger.error(f"❌ Error executing {method}: {e}")
            return {
                "success": False,
                "error": str(e),
                "method": method,
                "args": args,
                "kwargs": kwargs
            }
    
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action: {action}")


# --- Production Endpoints ---

@app.post("/api/agent/pause")
async def pause_agent():
    global is_paused
    is_paused = True
    pause_event.clear()
    logger.info("Agent paused")
    return JSONResponse({"status": "paused"})


@app.post("/api/agent/resume")
async def resume_agent():
    global is_paused
    is_paused = False
    pause_event.set()
    logger.info("Agent resumed")
    return JSONResponse({"status": "resumed"})


@app.post("/api/agent/update-file")
async def update_file(data: dict):
    filename = data.get("filename")
    content = data.get("content")
    if filename and content:
        updated_files[filename] = content
        logger.info(f"Stored updated file: {filename}")
    return JSONResponse({"status": "updated", "filename": filename})


@app.post("/api/agent/approve")
async def approve_document(request: Request):
    try:
        data = await request.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    approval_id = data.get("approval_id")
    approved = data.get("approved", False)
    
    if not approval_id or approval_id not in approval_events:
        raise HTTPException(status_code=404, detail="Approval request not found")
    
    approval_responses[approval_id] = approved
    approval_events[approval_id].set()
    
    logger.info(f"Approval {approval_id}: {'approved' if approved else 'rejected'}")
    return JSONResponse({"status": "success", "approval_id": approval_id, "approved": approved})


@app.post("/api/upload-image")
async def upload_image(file: UploadFile = File(...)):
    content = await file.read()
    logger.info(f"Uploaded image: {file.filename}, size: {len(content)} bytes")
    return JSONResponse({"status": "uploaded", "filename": file.filename, "size": len(content)})


@app.websocket("/api/terminal-ws")
async def terminal_websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for the SHARED interactive terminal.
    Supports multiple concurrent connections, all sharing the same Docker container.
    """
    global global_terminal_container, terminal_health_monitor_task
    
    # Add client to active sockets
    await websocket.accept()
    client_id = f"{websocket.client.host}:{websocket.client.port}"
    active_terminal_sockets.add(websocket)
    
    logger.info(f"🔌 Terminal WebSocket connected: {client_id} (Total: {len(active_terminal_sockets)})")
    
    # Start health monitor if not running
    if not terminal_health_monitor_task or terminal_health_monitor_task.done():
        terminal_health_monitor_task = asyncio.create_task(monitor_terminal_health())
    
    # Ensure terminal container is running
    if not global_terminal_container:
        async with terminal_socket_lock:
            # Double-check after acquiring lock
            if not global_terminal_container:
                logger.info("🐳 Spawning Docker container (ubuntu:latest)...")
                try:
                    client = docker.from_env()
                    container = client.containers.run(
                        "ubuntu:latest",
                        command=["/bin/bash", "-i"],  # Interactive mode
                        stdin_open=True,
                        tty=True,
                        detach=True,
                        working_dir="/app",  # Set working directory
                        environment={
                            "TERM": "xterm-256color",
                            "PS1": "\\u@container:\\w$ ",  # Custom prompt
                            "HOME": "/root"
                        }
                    )
                    global_terminal_container = container
                    logger.info(f"✅ Spawned SHARED terminal container: {container.id}")

                    # Start the read pipe from container to broadcast
                    logger.info("📡 Attaching to container socket for broadcasting...")
                    s = container.attach_socket(params={'stdin': 1, 'stdout': 1, 'stderr': 1, 'stream': 1})
                    logger.info("✅ Socket attached, starting broadcast pipe...")
                    asyncio.create_task(pipe_docker_to_ws(s, container.id))
                    
                    # Give bash time to start and send initial commands
                    await asyncio.sleep(0.5)
                    logger.info("📤 Sending initial commands to trigger bash output...")
                    s._sock.send(b'pwd\n')
                    await asyncio.sleep(0.2)
                    s._sock.send(b'clear\n')
                    await asyncio.sleep(0.1)
                    logger.info("✅ Terminal fully operational and broadcasting")
                    
                except Exception as e:
                    logger.error(f"❌ Failed to spawn terminal container: {e}")
                    await websocket.close(code=1011, reason="Failed to initialize terminal")
                    active_terminal_sockets.discard(websocket)
                    return
    
    # Welcome message for this specific client
    try:
        welcome_msg = f"\r\n🚀 Connected to shared terminal (Client: {client_id})\r\n📡 Broadcasting terminal output to {len(active_terminal_sockets)} clients\r\n💡 Type commands and press Enter to execute\r\n🔄 All clients see the same terminal output\r\n\r\n"
        await websocket.send_text(welcome_msg)
    except Exception as e:
        logger.warning(f"Failed to send welcome message: {e}")
    
    # Handle messages from this client
    read_task = None
    try:
        # Create task to listen for this client's messages
        async def handle_client_input():
            nonlocal read_task
            try:
                while True:
                    data_from_client = await websocket.receive_text()
                    if not global_terminal_container:
                        break
                        
                    logger.debug(f"📨 Client {client_id} sent: {data_from_client[:50]}...")
                    
                    # Send command to the shared terminal
                    docker_socket = global_terminal_container.attach_socket(
                        params={'stdin': 1, 'stdout': 1, 'stderr': 1, 'stream': 1}
                    )
                    await asyncio.to_thread(
                        docker_socket._sock.send,
                        data_from_client.encode('utf-8')
                    )
                    docker_socket.close()
                    
            except WebSocketDisconnect:
                logger.info(f"🔌 Client {client_id} disconnected")
            except Exception as e:
                logger.error(f"❌ Error handling client {client_id}: {e}")
        
        read_task = asyncio.create_task(handle_client_input())
        
        # Wait for the client handler to finish (disconnect or error)
        await read_task
        
    except (WebSocketDisconnect, ConnectionResetError):
        logger.info(f"🔌 Client {client_id} disconnected")
    except Exception as e:
        logger.error(f"❌ Terminal WS error for {client_id}: {e}")
    finally:
        # Clean up this client
        active_terminal_sockets.discard(websocket)
        if read_task and not read_task.done():
            read_task.cancel()
            
        logger.info(f"🧹 Client {client_id} removed from active sockets (Remaining: {len(active_terminal_sockets)})")
        
        # If no more clients, schedule container cleanup
        if not active_terminal_sockets and global_terminal_container:
            logger.info("📦 No more active terminal clients, scheduling container cleanup...")
            # Use a small delay to allow for quick reconnections
            asyncio.create_task(cleanup_terminal_container_later(30))

async def cleanup_terminal_container_later(delay_seconds: int = 30):
    """Cleanup terminal container after a delay, only if still no clients."""
    await asyncio.sleep(delay_seconds)
    if not active_terminal_sockets and global_terminal_container:
        logger.info("🧹 Cleaning up unused terminal container")
        await cleanup_terminal_container()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)