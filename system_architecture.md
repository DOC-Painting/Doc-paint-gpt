# Manus AI System Architecture

## Overview
This document outlines the architecture, service orchestration, and startup flow of the Manus AI system, based on the `start_all.sh` initialization script.

## Core Components

The system consists of 6 main components working in concert:

### 1. Backend API (The "Brain")
- **Port**: `8002`
- **Technology**: Python (FastAPI / Uvicorn)
- **Entry Point**: `app.api_server:app`
- **Role**: Central orchestration, API handling, agent management, Graphiti integration.
- **Logs**: `/tmp/manus_backend.log`

### 2. MCP Server (The "Tool Interface")
- **Port**: `8000`
- **Technology**: Python (Model Context Protocol)
- **Transport**: SSE (Server-Sent Events)
- **Role**: Standardized interface for agents to access tools and data.
- **Logs**: `/tmp/manus_mcp.log`

### 3. Frontend UI (The "Face")
- **Port**: `5173`
- **Technology**: React / Vite
- **Role**: User interface for chat, visualization, and control.
- **Logs**: `/tmp/manus_frontend.log`

### 4. Unified Sandbox (The "Body")
- **Container Name**: `manus-sandbox`
- **Role**: Isolated Docker environment where agents execute actions.
- **Internal Services**:
  - **Chrome**: Debug port `9222` (Browser Automation)
  - **Xvfb**: Virtual Framebuffer (Display)
  - **x11vnc**: VNC Server (Port `5900`, exposed via WebSocket)
  - **MetaGPT**: Multi-agent framework installed inside.

### 5. Specialized MCP Containers
- **Filesystem MCP**: 
  - Host Port: `3003` (Container: `8003`)
  - Role: Safe file operations.
- **Memory MCP**: 
  - Host Port: `3004` (Container: `8004`)
  - Role: Persistent memory storage.
- **Sequential Thinking MCP**: 
  - Port: `8005`
  - Role: Complex reasoning and planning.

### 6. Database
- **Postgres 17**: Port `5432` (Local System Service)

## Research & Spec Workflow

The system follows a strict 5-phase data flow as defined in `AGENT_01_AGENT_02_DATAFLOW.md`:

### Phase 1: Research (Agent 01)
- **Input**: User query via `/api/research/with_analysis`
- **Tools**: `browser-use` (navigation), `crawl4ai` (markdown extraction), `SequentialThinking` (reasoning).
- **Output**: Raw evidence, DOM captures, screenshots, browser metrics.

### Phase 2: Analysis (Agent 02)
- **Agent**: `DataAnalystAgent`
- **Input**: Research evidence + browser metrics.
- **Action**: Analyzes performance, accessibility, and visual quality (using `qwen3-vl`).
- **Output**: `DataAnalystInsights` (recommendation, confidence score, reasoning).

### Phase 3: Synthesis
- **Module**: `research_synthesis.py`
- **Action**: Combines research evidence and analyst insights.
- **Methodology**: Uses **GitHub Spec-Kit** templates (`app/prompt/spec_templates.py`).
- **Output**: 5 structured markdown files (`constitution.md`, `spec.md`, `plan.md`, `tasks.md`, `research.md`).

### Phase 4: Spec Generation
- **Action**: Writes the 5 markdown files to `/workspace/session_{session_id}/`.
- **Events**: Emits `spec_file_generated` and `spec_generation_complete` SSE events.

### Phase 5: HITL Review
- **Event**: `awaiting_approval`
- **UI**: Displays editable spec files and analyst report.
- **Action**: User approves (`/api/specs/approve`) or rejects (`/api/specs/reject`).
- **Handoff**: On approval, triggers Loop 2 (Builder Agent) to implement the specs.

## Agent 03: Builder (Loop 2)

The Builder Agent (MetaGPT) is responsible for the autonomous implementation of the approved specifications.

### 1. Input Contract
- **Trigger**: User approval via `/api/specs/approve`.
- **Source**: Reads the 5 spec files from `/workspace/session_{session_id}/`.
- **Files**:
  - `constitution.md`: Non-negotiable guardrails.
  - `spec.md`: User stories and requirements.
  - `plan.md`: Implementation phases.
  - `tasks.md`: Execution checklist.
  - `research.md`: Context and citations.

### 2. Execution Environment
- **Container**: `manus-sandbox`
- **Workspace**: `/workspace/session_{session_id}/` (Persistent Docker volume)
- **Tools**: Terminal (Linux-Buster), Code Editor (LLM-based).

### 3. Workflow
1.  **Read Specs**: Loads the spec kit to understand requirements and constraints.
2.  **Execute Plan**: Follows `tasks.md` step-by-step.
3.  **Enforce Constitution**: Checks every action against `constitution.md`.
4.  **Report Progress**: Streams terminal output and build status to the UI.

## Startup Sequence (`start_all.sh`)

1.  **Pre-Start Cleanup**: 
    - Terminates processes on ports 8000, 8002, 5173, 3003, 3004, etc.
    - Removes old Docker containers (`manus-filesystem-mcp`, `manus-memory-mcp`).
2.  **Database Check**: Ensures Postgres 17 is running.
3.  **Sandbox Initialization**: 
    - Checks for `manus-unified-sandbox` image (builds if missing).
    - Starts `manus-sandbox` container.
    - Verifies Chrome DevTools (9222) and MCP services (3003, 3004).
4.  **VNC Services**: Verifies/Starts `Xvfb` and `x11vnc` inside the sandbox.
5.  **Server Launch**:
    - Starts MCP Server (8000).
    - Starts Backend API (8002).
    - Checks Graphiti API health.
6.  **UI Launch**: Starts Frontend (5173).
7.  **MetaGPT Install**: Installs MetaGPT in the sandbox (background process).

## Service Ports Summary

| Service | Port | Protocol | Description |
| :--- | :--- | :--- | :--- |
| **Frontend** | `5173` | HTTP | Web UI |
| **Backend** | `8002` | HTTP | Main API |
| **MCP Server** | `8000` | SSE | Tool Protocol |
| **Filesystem MCP** | `3003` | HTTP | File Access |
| **Memory MCP** | `3004` | HTTP | Memory Access |
| **Chrome Debug** | `9222` | HTTP/WS | Browser Automation |
| **VNC** | `5900` | TCP | Remote Desktop |
| **VNC WebSocket** | `6080` | WS | VNC over Web |
| **Postgres** | `5432` | TCP | Database |

## Management Commands

**Stop All Services:**
```bash
pkill -f 'uvicorn.*api_server'
pkill -f 'app.mcp.server'
pkill -f 'vite.*5173'
docker stop manus-sandbox manus-filesystem-mcp manus-memory-mcp manus-sequential-thinking
```

**View Logs:**
- Backend: `tail -f /tmp/manus_backend.log`
- MCP: `tail -f /tmp/manus_mcp.log`
- Frontend: `tail -f /tmp/manus_frontend.log`
- Sandbox: `docker logs -f manus-sandbox`
