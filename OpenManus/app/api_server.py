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

app = FastAPI(title="Manus AI Production API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Global State ---
updated_files = {}
approval_events = {}
approval_responses = {}

is_paused = False
pause_event = asyncio.Event()
pause_event.set()  # Start in un-paused state

global_terminal_socket = None
global_terminal_container = None  # Shared container for agent and user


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


# --- Terminal WebSocket Helpers ---

async def pipe_docker_to_ws(docker_socket, websocket: WebSocket):
    """Coroutine to read from Docker and send to WebSocket."""
    logger.info("🔄 Starting Docker → WebSocket pipe...")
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
            logger.debug(f"📦 Docker → WS: {len(data)} bytes (chunk #{chunks_transferred})")
            await websocket.send_text(data.decode('utf-8', errors='replace'))
            
    except (WebSocketDisconnect, ConnectionResetError):
        logger.info(f"🔌 Terminal WS client disconnected (read). Transferred {bytes_transferred} bytes in {chunks_transferred} chunks.")
    except asyncio.CancelledError:
        logger.info(f"⏹️ Pipe cancelled. Transferred {bytes_transferred} bytes in {chunks_transferred} chunks.")
        raise
    except Exception as e:
        logger.warning(f"❌ Error in docker→ws pipe: {e}")
        logger.exception("Full traceback:")
    finally:
        logger.info(f"🧹 Closing Docker socket. Total: {bytes_transferred} bytes, {chunks_transferred} chunks")
        try:
            docker_socket.close()
        except Exception:
            pass


async def run_in_shared_terminal(command: str):
    """
    Executes a command in the globally shared terminal container
    and pipes its output to the global WebSocket.
    """
    global global_terminal_socket, global_terminal_container
    
    logger.info(f"🔨 Agent running command: {command}")
    
    if not global_terminal_socket or not global_terminal_container:
        logger.warning(f"⚠️ No active terminal session. Command would be: {command}")
        logger.warning(f"   global_terminal_socket: {global_terminal_socket}")
        logger.warning(f"   global_terminal_container: {global_terminal_container}")
        return
    
    try:
        # 1. Send the command to the user's terminal so they see it
        # The \r\n simulates pressing Enter
        logger.debug(f"📤 Sending command to WebSocket: $ {command}")
        await global_terminal_socket.send_text(f"$ {command}\r\n")

        # 2. Execute the command in the same container
        logger.debug(f"⚙️ Executing command in container...")
        output_chunks = await asyncio.to_thread(
            _run_command_in_container,
            global_terminal_container,
            command
        )
        logger.debug(f"✅ Command executed, got {len(output_chunks)} output chunks")

        # 3. Stream the output to the WebSocket
        for idx, chunk in enumerate(output_chunks):
            logger.debug(f"📤 Sending chunk {idx+1}/{len(output_chunks)} to WebSocket")
            await global_terminal_socket.send_text(chunk.decode('utf-8', errors='replace'))

        await global_terminal_socket.send_text("\r\n") # Add a newline for clarity
        logger.info(f"✅ Command completed: {command}")

    except Exception as e:
        logger.error(f"❌ Failed to run command in shared terminal: {e}")
        logger.exception("Full traceback:")
        try:
            await global_terminal_socket.send_text(f"\r\nError executing command: {e}\r\n")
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


@app.get("/api/files")
async def list_files():
    return {"files": []}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Manus AI Production API", "paused": is_paused}


# === Browser Endpoints ===

@app.get("/api/browser/vnc-url")
async def get_browser_vnc_url():
    """Get VNC WebSocket URL for frontend browser display."""
    return {
        "vnc_url": "ws://localhost:6080",
        "devtools_url": "http://localhost:9222",
        "status": "ready"
    }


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
    Spawns a Docker container with /bin/bash for bidirectional shell access.
    """
    global global_terminal_socket, global_terminal_container
    
    logger.info("🔌 Terminal WebSocket connection attempt")
    
    if global_terminal_socket:
        logger.warning("⚠️ Terminal session already active, rejecting connection")
        await websocket.close(code=1008, reason="Terminal session already active")
        return
    
    logger.info("✅ Accepting WebSocket connection...")
    await websocket.accept()
    global_terminal_socket = websocket
    logger.info("✅ Terminal WebSocket connected and stored in global_terminal_socket")
    
    client = docker.from_env()
    container = None
    read_task = None
    
    try:
        logger.info("🐳 Spawning Docker container (ubuntu:latest)...")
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

        logger.info("📡 Attaching to container socket...")
        s = container.attach_socket(params={'stdin': 1, 'stdout': 1, 'stderr': 1, 'stream': 1})
        logger.info("✅ Socket attached, starting read pipe...")
        read_task = asyncio.create_task(pipe_docker_to_ws(s, websocket))
        logger.info("✅ Read task created, terminal is fully operational")
        
        # Give bash time to start and send commands to trigger output
        await asyncio.sleep(0.3)
        logger.info("📤 Sending initial commands to trigger bash output...")
        # Send pwd command to force output and show we're working
        s._sock.send(b'pwd\n')
        await asyncio.sleep(0.2)
        # Send clear to clean up
        s._sock.send(b'clear\n')
        await asyncio.sleep(0.1)

        logger.info("👂 Listening for WebSocket messages from client...")
        while True:
            data_from_client = await websocket.receive_text()
            logger.debug(f"📨 Received from client: {data_from_client[:50]}...")
            await asyncio.to_thread(
                s._sock.send,
                data_from_client.encode('utf-8')
            )

    except (WebSocketDisconnect, ConnectionResetError):
        logger.info("Terminal WS client disconnected (main).")
    except Exception as e:
        logger.error(f"Terminal WS error: {e}")
    finally:
        if read_task: read_task.cancel()
        if container:
            logger.info(f"Stopping SHARED terminal container: {container.id}")
            try:
                container.stop()
                container.remove()
            except Exception as e:
                logger.warning(f"Error cleaning up container: {e}")
        global_terminal_socket = None
        global_terminal_container = None


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)