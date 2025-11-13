# OpenManus Proxy Endpoints Documentation

## 1. Purpose

This guide catalogues the HTTP and WebSocket endpoints that power the OpenManus proxy interfaces. Use it to understand which proxy IDs map to which capabilities and how to invoke them from agents or human-operated clients.

## 2. Interface Summary

| Interface | Proxy IDs | Core Capabilities | Anchor Endpoints |
| --- | --- | --- | --- |
| Chat History | `chat`, `conversation`, `history`, `research`, `agent` | Streaming/non-streaming chat, research sessions, agent workflows | `/api/chat/*`, `/api/agent-*`, `/api/system_prompt` |
| Browser Control | `browser`, `cdp`, `browser_use`, `vnc` | Chrome DevTools automation, high-level actions, VNC streaming | `/api/browser/execute`, `/api/browser/tools`, `/api/browser/vnc-ws` |
| Terminal Control | `terminal`, `bash`, `cli`, `filesystem` | Interactive shell, file CRUD, command docs | `/api/terminal-ws`, `/api/terminal`, `/api/files/*` |
| Code Editor | `editor`, `code_editor`, `programming`, `visualization` | File authoring, code execution, visualization | `/api/code/*`, `/api/execute-python`, `/api/visualize` |

## 3. Interface Details

### 3.1 Chat History Interface

- **Proxy IDs:** `chat`, `conversation`, `history`, `research`, `agent`
- **Scope:** Session-aware conversation, research chat, and structured agent workflows.

| Endpoint | Method | Purpose | Notes |
| --- | --- | --- | --- |
| `/api/chat/conversational` | GET / POST | Lightweight chat interface | GET streams via SSE, POST returns full response |
| `/api/chat/research` | GET / POST | Research-mode chat with persistent history | Supports `DELETE /api/chat/research/{session_id}` and session listing |
| `/api/research-chat` | GET | Metadata about research chat | Useful for UI discovery |
| `/api/agent-stream` | GET | Structured workflow stream (SSE) | Pairs with pause/resume/approve endpoints |
| `/api/agent/pause` | POST | Pause active agent workflow | Requires workflow ID payload |
| `/api/agent/resume` | POST | Resume paused workflow | |
| `/api/agent/approve` | POST | Human approval gate | |
| `/api/agent/update-file` | POST | Update files during workflow | |
| `/api/chat` | GET | Program directory for chat endpoints | |
| `/api/system_prompt` | GET | Current system prompt | Handy for prompt debugging |

**Sample SSE payload**

```json
{
  "type": "message_chunk",
  "content": "How can I help you today?"
}
```

### 3.2 Browser Control Interface

- **Proxy IDs:** `browser`, `cdp`, `browser_use`, `vnc`
- **Scope:** Chrome DevTools automation, browser-use high-level actions, annotated screenshots, VNC streaming.

| Endpoint | Method | Purpose | Notes |
| --- | --- | --- | --- |
| `/api/browser/execute` | POST | **Primary** dispatcher for all browser actions | Returns state, available tools, action result |
| `/api/browser/tools` | GET | Catalogue of 27 DevTools and browser-use actions | Include action schema |
| `/api/browser/state` | GET | Snapshot of DOM, URL, tabs | |
| `/api/browser/vision-context` | GET | Combined screenshot + semantic context JSON | Great for vision models |
| `/api/browser/annotated-screenshot` | GET | Numbered screenshot mapping | |
| `/api/browser/initialize` | POST | Open a controlled browser session | |
| `/api/browser/navigate` | POST | Navigate to URL | |
| `/api/browser/screenshot` | POST | Capture screenshot | |
| `/api/browser/command` | POST | Low-level DevTools command passthrough | |
| `/api/browser/vnc-url` | GET | Connection info for VNC proxy | |
| `/api/browser/vnc-ws` | WebSocket | Real-time VNC bridge | Streams raw framebuffer |

**DevTools Coverage**

- Input automation: `click`, `drag`, `fill`, `fill_form`, `handle_dialog`, `hover`, `press_key`, `upload_file`
- Navigation: `close_page`, `list_pages`, `navigate_page`, `new_page`, `select_page`, `wait_for`
- Debugging: `evaluate_script`, `get_console_message`, `list_console_messages`, `take_screenshot`, `take_snapshot`
- Network: `get_network_request`, `list_network_requests`
- Performance: `performance_analyze_insight`, `performance_start_trace`, `performance_stop_trace`
- Emulation: `emulate`, `resize_page`

### 3.3 Terminal Control Interface

- **Proxy IDs:** `terminal`, `bash`, `cli`, `filesystem`
- **Scope:** Interactive shell, non-interactive command execution, file management.

| Endpoint | Method | Purpose | Notes |
| --- | --- | --- | --- |
| `/api/terminal-ws` | WebSocket | **Primary** shared terminal session | Multiplexed clients supported |
| `/api/terminal` | GET | Terminal documentation + command reference | Useful for exposing available tools |
| `/api/files/tree` | GET | Recursive file tree | Accepts `path`/`depth` query |
| `/api/files/list` | GET | Directory listing | |
| `/api/files/read` | GET | File content | |
| `/api/files/write` | POST | Write/overwrite file | |
| `/api/files/create` | POST | Create file or directory | |
| `/api/files/delete` | DELETE | Remove file or directory | |
| `/api/execute-bash` | POST | Non-interactive bash command | Returns stdout/stderr |

**Terminal payload example**

```json
{
  "terminal_output": "$ ls -la\n...",
  "command": "ls -la"
}
```

### 3.4 Code Editor Interface

- **Proxy IDs:** `editor`, `code_editor`, `programming`, `visualization`
- **Scope:** File creation/editing, Python execution, visualization helpers.

| Endpoint | Method | Purpose | Notes |
| --- | --- | --- | --- |
| `/api/code/create` | POST | **Primary** file creation with syntax awareness | |
| `/api/code/edit` | POST | Edit existing file sections | |
| `/api/code/read` | GET | Read file contents | |
| `/api/code/delete` | DELETE | Remove file | |
| `/api/code/list` | GET | List directory contents | |
| `/api/code` | GET | Editor documentation | |
| `/api/execute-python` | POST | Execute Python snippet | Returns captured stdout/stderr |
| `/api/visualize` | POST | Generate charts/insights from JSON | Supports `png`/`html` outputs |
| `/api/plan` | POST | Optional planning helper | Breaks tasks into steps |

**Supported languages:** python, javascript, typescript, html, css, json, yaml, markdown, bash, sql, dockerfile, go, rust, java, cpp, c, php, ruby, swift, kotlin

## 4. Tool Discovery & Qdrant Integration

### 4.1 Tool Catalogue Endpoints

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/api/tools/all` | GET | List all registered tools |
| `/api/tools/{uuid}` | GET | Retrieve tool by UUID |
| `/api/tools/proxy/{proxy_id}` | GET | Filter tools by proxy ID |
| `/api/tools/name/{name}` | GET | Fetch tool by name |
| `/api/tools/module/{module}` | GET | Filter tools by functional module |
| `/api/tools/search` | GET | Text-based search (placeholder for Qdrant vector search) |
| `/api/tools/vectorize` | POST | Generate embeddings for tool descriptions |

### 4.2 Tool Inventory

| Tool Name | Proxy IDs | Interface | Description |
| --- | --- | --- | --- |
| `browser_use` | `browser`, `cdp`, `browser_use` | Browser | High-level browser actions (16 verbs) |
| `bash` | `terminal`, `bash`, `cli` | Terminal | Execute shell commands |
| `str_replace_editor` | `file_editor`, `filesystem`, `code_editor` | Terminal | Structured file edits |
| `python_execute` | `code_execution`, `python`, `programming` | Editor | Run Python snippets |
| `web_search` | `web_search`, `search`, `research` | Browser | Multi-engine search |
| `mcp` | `mcp`, `server_integration`, `external_tools` | Browser | Model Context Protocol bridge |
| `terminal_commands` | `terminal`, `help`, `reference` | Terminal | Command cheat sheet |
| `computer_use` | `computer`, `gui`, `desktop` | Browser | Desktop automation |
| `crawl4ai` | `web_crawler`, `crawl`, `data_extraction` | Browser | Advanced web crawling |
| `planning` | `planning`, `orchestration`, `workflow` | Editor | Task orchestration |
| `create_chat_completion` | `llm`, `chat`, `completion` | Chat | LLM completion wrapper |
| `terminate` | `control`, `terminate`, `cleanup` | Terminal | Process termination |
| `ask_human` | `human`, `interaction`, `input` | Chat | Human-in-the-loop handoff |
| `data_visualization` | `visualization`, `chart`, `data` | Editor | Chart generation |

**Standard tool payload**

```json
{
  "uuid": "tool-uuid",
  "name": "tool_name",
  "module": "category",
  "description": "Tool description...",
  "proxy_ids": ["proxy1", "proxy2"],
  "parameters": {
    "type": "object",
    "properties": {"...": {}},
    "required": ["..."]
  },
  "example": {
    "tool_name": "tool_name",
    "params": {"...": "..."}
  }
}
```

## 5. Usage Playbooks

### 5.1 For Agents

1. Discover available programs via `GET /api/chat` and `GET /api/system_prompt`.
2. Select interface based on task: browser automation (`POST /api/browser/execute`), shell commands (`/api/terminal-ws`), etc.
3. Query `GET /api/tools/proxy/{proxy_id}` to locate the right tool capability.
4. Execute tool-specific endpoints and persist session IDs when available.

### 5.2 For Human Operators

1. Choose chat mode (conversational, research, agent workflow).
2. Launch browser control for visual automation or inspection.
3. Open terminal WebSocket for interactive shell access.
4. Use code editor endpoints for file updates or visualizations.

## 6. Current Operational Status

- ✅ All interfaces live (chat, browser, terminal, editor).
- ✅ SSE and WebSocket streaming models verified.
- ✅ Tool catalogue synced with Qdrant embedding pipeline.
- ✅ VNC bridge exposes real-time browser frames.
- ✅ Session-aware workflows supported (research chat, agent streams).
- ✅ Proxy IDs documented for routing and discovery.

**Proxy ID routing recap**

- `chat`: conversation, research, workflow management
- `browser`: web automation and DevTools control
- `terminal`: shell and filesystem operations
- `editor`: code authoring and visualization

This structured overview should make it faster to onboard new agents or engineers, keep the proxy catalog synchronized with Qdrant, and serve as a reference when extending the API surface.