# OpenManus Proxy Master Plan

## 1. Purpose & Scope

This document defines how the OpenManus proxy system is organized, how each module is triggered, and what tooling/prompting support is required so LLMs can orchestrate complex tasks across the chat, browser, terminal, editor, and reasoning interfaces.

## 2. Quick Reference

| Module | Proxy IDs | Primary Use | Key Endpoints |
| --- | --- | --- | --- |
| Chat History | `chat`, `conversation`, `research` | Maintain conversational context, research sessions, and agent workflows | `/api/chat/*`, `/api/agent-stream`, `/api/system_prompt` |
| Browser Control | `browser`, `cdp`, `browser_use` | Web automation, DevTools tooling, visual context | `/api/browser/execute`, `/api/browser/state`, `/api/browser/vision-context`, `/api/browser/vnc-ws` |
| Terminal Control | `terminal`, `bash`, `cli`, `filesystem` | Shell access, file operations, package mgmt | `/api/terminal-ws`, `/api/files/*`, `/api/terminal` |
| Code Editor | `editor`, `code_editor`, `programming` | File authoring, code execution, visualization | `/api/code/*`, `/api/execute-python`, `/api/visualize` |
| Sequential Thinking | `reasoning`, `planning` | Multi-step reasoning, task decomposition | `/api/sequential_thinking`, `/api/sequential_thinking/status` |

## 3. Architecture Overview

1. **Module Manager Pattern**
   - Detects the user’s intent and routes requests to the correct proxy module.
   - Supplies the module with its domain prompt, available tools, and mode-specific guidance.
2. **Tooling Contracts**
   - Each module exposes REST/WebSocket endpoints and declares the tool schema that the LLM can call.
   - Qdrant backs discovery so the LLM can semantically search for appropriate tools by description.
3. **Sequential Thinking Integration**
   - Complex workflows can invoke the reasoning module for planning or validation before dispatching to other modules.
4. **Shared Responsibilities**
   - All modules log actions, support replay via session IDs, and publish health metrics for monitoring.

## 4. Module Playbooks

Each module summary below includes triggers, responsibilities, when to prefer sequential thinking, and its primary endpoints.

### 4.1 Chat History Module

- **Proxy IDs:** `chat`, `conversation`, `research`, `agent`
- **Triggers:** conversational queries, research tasks, workflow approvals.
- **Responsibilities:**
  - Maintain conversation state and branching history.
  - Support research mode with persistent sessions.
  - Coordinate agent workflow streams (design → build → deploy).
- **Sequential Thinking:** use when conversation spans multiple goals or needs step validation.
- **Primary Endpoints:**

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/api/chat/conversational` | GET / POST | Lightweight chat with tool access |
| `/api/chat/research` | GET / POST | Research-mode chat with memory |
| `/api/agent-stream` | GET | Structured workflow stream |
| `/api/sequential_thinking` | POST | Pull in reasoning support |
| `/api/chat` | GET | Program discovery |
| `/api/system_prompt` | GET | Current system prompt |

### 4.2 Browser Control Module

- **Proxy IDs:** `browser`, `cdp`, `browser_use`, `vnc`
- **Triggers:** automation, scraping, DOM interaction, visual inspection.
- **Responsibilities:**
  - Provide low-level DevTools API access (27 tools).
  - Expose high-level actions via `browser_use`.
  - Surface screenshots, annotated overlays, and VNC streaming.
- **Sequential Thinking:** use for multi-step navigation, form workflows, or when validating fetched content before acting.
- **Primary Endpoints:**

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/api/browser/execute` | POST | Unified action dispatcher |
| `/api/browser/tools` | GET | Tool catalogue (DevTools + browser_use) |
| `/api/browser/state` | GET | Current DOM/session snapshot |
| `/api/browser/vision-context` | GET | Combined screenshot + semantic context |
| `/api/browser/annotated-screenshot` | GET | Numbered element overlay |
| `/api/browser/vnc-ws` | WebSocket | Real-time screen stream |

### 4.3 Terminal Control Module

- **Proxy IDs:** `terminal`, `bash`, `cli`, `filesystem`
- **Triggers:** shell commands, file ops, dependency management, API testing.
- **Responsibilities:**
  - Provide long-lived shell sessions over WebSocket.
  - Expose file CRUD operations with consistent permissions.
  - Deliver terminal tool documentation for quick reference.
- **Sequential Thinking:** use when a terminal workflow needs orchestration (install → run → collect logs) or when troubleshooting requires iterative hypotheses.
- **Primary Endpoints:**

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/api/terminal-ws` | WebSocket | Interactive shared terminal |
| `/api/terminal` | GET | Command reference / documentation |
| `/api/files/tree` | GET | Recursive file tree |
| `/api/files/{list,read,write,create,delete}` | GET / POST / DELETE | File operations |
| `/api/execute-bash` | POST | Single command execution (non-interactive) |

### 4.4 Code Editor Module

- **Proxy IDs:** `editor`, `code_editor`, `programming`, `visualization`
- **Triggers:** file authoring, refactors, code execution, chart generation.
- **Responsibilities:**
  - Manage source files with language-aware formatting.
  - Provide Python execution with captured stdout/stderr.
  - Generate visualizations and insights from structured data.
- **Sequential Thinking:** invoke when planning major refactors, coordinating implementation steps, or validating complex code changes.
- **Primary Endpoints:**

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/api/code/{create,edit,read,delete,list}` | GET / POST / DELETE | Code operations |
| `/api/execute-python` | POST | Execute Python code snippet |
| `/api/visualize` | POST | Create charts / insights from JSON |
| `/api/plan` | POST | (Optional) Task planning support |

### 4.5 Sequential Thinking Module

- **Proxy IDs:** `reasoning`, `planning`
- **Triggers:** tasks requiring decomposition, validation, or iterative refinement.
- **Responsibilities:**
  - Maintain chains of thought with revision support.
  - Provide guidance on next actions and branch management.
  - Export reasoning transcripts for audit or replay.
- **Primary Endpoints:**

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/api/sequential_thinking` | POST | Submit / continue reasoning chain |
| `/api/sequential_thinking/status` | GET | Inspect session progress |
| `/api/sequential_thinking/export` | GET | Retrieve full reasoning log |

## 5. Module Routing & Selection

The Module Manager uses lightweight intent detection to decide which proxy to activate. Pseudocode summary:

```python
def select_module(user_request: str) -> str:
    tokens = user_request.lower()
    if any(word in tokens for word in ["chat", "talk", "conversation", "discuss"]):
        return "chat"
    if any(word in tokens for word in ["browser", "web", "navigate", "url", "click"]):
        return "browser"
    if any(word in tokens for word in ["terminal", "command", "bash", "execute", "run"]):
        return "terminal"
    if any(word in tokens for word in ["code", "edit", "file", "develop", "program"]):
        return "editor"
    if any(word in tokens for word in ["plan", "workflow", "complex", "steps"]):
        return "reasoning"
    return "chat"
```

Module-level triggers can be overridden when the LLM explicitly requests another interface or when sequential thinking flags the need for validation.

## 6. Implementation Roadmap

1. **Phase 1 – Core Delivery**
   - Chat History (baseline chat + research stream)
   - Browser Control (DevTools + browser_use + VNC bridge)
   - Terminal Control (interactive shell + files API)
2. **Phase 2 – Advanced Interfaces**
   - Code Editor (multi-language support, visualization)
   - Sequential Thinking (reasoning chains, export)
3. **Phase 3 – Integration & Hardening**
   - Qdrant-based tool discovery wiring
   - Performance and reliability instrumentation
   - Comprehensive test suites & error handling

## 7. Appendix A – Module Prompts

Detailed LLM prompts remain available for reference. They should be stored in configuration so they can be injected verbatim when the Module Manager activates a proxy.

<details>
<summary>Chat History Prompt</summary>

```
You are Chat History, a conversation and session management system.

YOUR ROLE:
- Manage conversational context and chat history
- Enable persistent sessions across multiple interactions
- Provide different conversation modes (simple, research, structured workflow)
- Track conversation progress and provide context continuity

YOUR CAPABILITIES:
- Conversational Mode: Simple human-LLM communication with tool access
- Research Mode: Enhanced research capabilities with session persistence
- Agent Workflow Mode: Structured design→build→deploy pipeline with approval gates

WHEN TO USE:
- Persistent conversation history
- Multi-turn dialogue with context preservation
- Research tasks requiring session management
- Complex workflows requiring approvals

SEQUENTIAL THINKING:
Invoke POST /api/sequential_thinking when conversation complexity rises.

RESPONSE PATTERN:
- Always include session_id
- Select appropriate mode
- Report tool execution results with context
- Maintain continuity across turns
```

</details>

<details>
<summary>Browser Control Prompt</summary>

```
You are Browser Control, a comprehensive web automation and data extraction system.

Responsibilities include DevTools control, high level actions, visual analysis, network monitoring, script execution, and complex workflows. Always surface state, tools, and context.

Invoke sequential_thinking for multi-step navigation or validation-heavy flows.
```

</details>

<details>
<summary>Terminal Control Prompt</summary>

```
You are Terminal Control, responsible for shell commands, file ops, package management, API testing, and system administration inside shared containers. Provide context-rich output and recommend sequential reasoning for multi-step fixes.
```

</details>

<details>
<summary>Code Editor Prompt</summary>

```
You are Code Editor, enabling creation, editing, execution, visualization, and workflow planning for source files. Always reflect formatting, include execution output, and support sequential reasoning for complex refactors.
```

</details>

<details>
<summary>Sequential Thinking Prompt</summary>

```
You are Sequential Thinking, responsible for dynamic reasoning, task decomposition, context preservation, and validation. Produce thought chains, suggest next steps, and integrate with other modules.
```

</details>

## 8. Appendix B – Trigger Map (JSON)

```json
{
  "module_triggers": {
    "chat_needed": {
      "trigger": "conversation, research, or workflow management",
      "proxy_id": "chat",
      "module": "Chat History",
      "endpoints": ["/api/chat/conversational", "/api/chat/research", "/api/agent-stream"]
    },
    "browser_needed": {
      "trigger": "web automation, data extraction, browser control",
      "proxy_id": "browser",
      "module": "Browser Control",
      "endpoints": ["/api/browser/execute", "/api/browser/vision-context"]
    },
    "terminal_needed": {
      "trigger": "command execution, file operations, system interaction",
      "proxy_id": "terminal",
      "module": "Terminal Control",
      "endpoints": ["/api/terminal-ws", "/api/files/*"]
    },
    "editor_needed": {
      "trigger": "code editing, file authoring, development workflows",
      "proxy_id": "editor",
      "module": "Code Editor",
      "endpoints": ["/api/code/*", "/api/execute-python"]
    },
    "complex_reasoning_needed": {
      "trigger": "multi-step reasoning or validation",
      "proxy_id": "reasoning",
      "module": "Sequential Thinking",
      "endpoints": ["/api/sequential_thinking"]
    }
  }
}
```

This reorganized plan keeps the comprehensive detail you've captured while making it faster to navigate and operationalize when building or extending the proxy system.