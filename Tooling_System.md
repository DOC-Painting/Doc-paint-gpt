
# OpenManus Tooling System

This document captures the finalized tooling architecture for OpenManus, including the rotary catalog, browser session manager, DevTools discovery pipeline, and vector-backed retrieval strategy.

## Tool Catalog (Central Definitions)

The central tool registry is located at:

- [`OpenManus/app/memory/tool_catalog.py`](file:///home/thedoc/metagpt/OpenManus/app/memory/tool_catalog.py)

This file remains the canonical registry for statically defined tools (terminal, browser-use, planning, etc.). Dynamic entries (Chrome DevTools commands, recipe sequences) are injected at runtime via the rotary ingestion process described below, but still normalize to the same schema before reaching the LLM.

### Dynamic Tool Ingestion (Browser Manager → Rotary)

- **Discovery Source**: `http://localhost:19222/json/protocol` (Chrome DevTools) plus sandbox health checks
- **Normalizer**: Browser Session Manager converts `{domain, command}` into `ToolRecord` objects (name, slug, description, parameters, prerequisites, sample usage)
- **Recipe Builder**: Common multi-step workflows (e.g. `Page.enable → DOM.getDocument → DOM.querySelector`) are serialized as `ToolRecipe` entries referencing individual tool IDs
- **Persistence**: Entries are pushed into the rotary catalog and upserted into Qdrant (vector index) with shared UUIDs so metadata + embeddings stay in sync

### Tool & Recipe Lifecycle

1. **Discovery** – When the sandbox signals DevTools availability, the session manager fetches the protocol schema and compiles any static tool definitions.
2. **Normalization** – Commands are mapped into `ToolRecord` entries with natural language summaries, parameter specs, prerequisites, and sample invocations. Multi-step workflows become `ToolRecipe` resources referencing the underlying tool IDs in order.
3. **Embedding & Storage** – Each tool/recipe is embedded (nomic 1.5 768-d) and upserted into Qdrant with shared UUIDs while the rotary catalog stores the structured payload. Metadata tags (source, category, requires_target, permissions) stay consistent across both stores.
4. **Caching & Serving** – Hot tool IDs are hydrated into Redis/in-process caches for instant rotary responses; Qdrant handles semantic search during retrieval. The Browser Session Manager decides whether to send full schemas or reminder payloads based on session state.
5. **Feedback & Refresh** – Execution outcomes feed back into the catalog for logging/optimization. When the DevTools protocol version changes or recipes are updated, the ingestion pipeline re-runs to refresh schemas, embeddings, and caches atomically.

## Tool Call Rotary (Client Interface)

Documented in `browser_automation_comprehensive_guide.md` under "📋 Tool Call Rotary (Client Interface)". The Browser Session Manager front-loads the rotary by detecting when the sandbox DevTools endpoint is live, fetching the full Chrome DevTools schema, normalizing it into `ToolRecord` / `ToolRecipe` entries, and pushing both schemas and embeddings into the shared catalog + Qdrant. The rotary broker then:

1. Serves full tool schemas on the first session touch, then reminder payloads thereafter (driven by `BrowserSession.should_send_full_tools()`)
2. Routes execution requests to the appropriate module proxy (terminal, browser-use, CDP, etc.) using the normalized tool ID
3. Tracks hot tools and hydrates a Redis/in-process cache for instant execution lookups while Qdrant holds the long-term vectors

## Proxy Endpoints & Source Files

### Terminal Proxy

- **Endpoint**: `/api/terminal`
- **Source**: [`OpenManus/app/api/terminal_api.py`](file:///home/thedoc/metagpt/OpenManus/app/api/terminal_api.py)
- **Description**: Provides access to the shared interactive shell running inside the sandbox container
- **Features**: Execute bash commands, manage files under /workspace, invoke external APIs via curl and other CLI tools

### Browser-Use Proxy Chat Research - terminal

- **Endpoint**: `/api/browser-use`
- **Source**: [`OpenManus/app/api/browser_use_api.py`](file:///home/thedoc/metagpt/OpenManus/app/api/browser_use_api.py)
- **Description**: High-level browser automation tool for research and web interaction
- **Features**: Navigate websites, extract data, fill forms, research automation with 17 high-level actions

### Browser Rotary Proxy (CDP + Browser Control)

- **Endpoint**: `/api/browser/execute` (with helper GET endpoints)
- **Source**: [`OpenManus/app/api/browser_proxy.py`](file:///home/thedoc/metagpt/OpenManus/app/api/browser_proxy.py)
- **Description**: Entry point that bridges Metagpt with the Browser Session Manager and rotary catalog
- **Features**:
  - Forwards goals/params to the session manager, which handles DevTools discovery, tool diffing, and hint generation
  - Returns smart responses: session context, action results, available tools (full schema on bootstrap, reminders afterward), state diffs, and guidance hints
  - Ensures the orchestrator never handles raw CDP calls directly—everything flows through the rotary framework

### Sequential Thinking Proxy

- **Endpoint**: `/api/sequential_thinking`
- **Source**: [`OpenManus/app/api/sequential_thinking_api.py`](file:///home/thedoc/metagpt/OpenManus/app/api/sequential_thinking_api.py)
- **Description**: Dynamic reasoning system for complex multi-step tasks (second-level LLM in the hierarchy)
- **Features**: Context preservation, error prevention, progress tracking, revision capability; consumes rotary metadata to enforce structured plans

### Code Editor Proxy

- **Endpoint**: `/api/code`
- **Source**: [`OpenManus/app/api/code_api.py`](file:///home/thedoc/metagpt/OpenManus/app/api/code_api.py)
- **Description**: Development editor for writing and managing code after documentation/PRD phase
- **Features**: File creation/editing, multi-language support, syntax highlighting, git integration

### System Prompt Proxy

- **Endpoint**: `/api/system_prompt`
- **Source**: [`OpenManus/app/api/system_prompt.py`](file:///home/thedoc/metagpt/OpenManus/app/api/system_prompt.py)
- **Description**: Provides the agent's system prompt with identity, philosophy, and capabilities overview
- **Features**: Identity management, capability documentation, ethical guidelines

## Core Tool Architecture Components

### Base Tool Framework

- **Source**: [`OpenManus/app/tool/base.py`](file:///home/thedoc/metagpt/OpenManus/app/tool/base.py)
- **Description**: Defines the `BaseTool` class that all tools must inherit from
- **Features**: Tool result handling with `ToolResult`, `CLIResult`, and `ToolFailure` classes; standardized tool execution interface and parameter conversion

### Tool Collection Management

- **Source**: [`OpenManus/app/tool/tool_collection.py`](file:///home/thedoc/metagpt/OpenManus/app/tool/tool_collection.py)
- **Description**: `ToolCollection` class for managing multiple tools
- **Features**: Tool execution orchestration and result aggregation; dynamic tool addition and retrieval mechanisms

### MCP (Model Context Protocol) Integration

- **Source**: [`OpenManus/app/tool/mcp.py`](file:///home/thedoc/metagpt/OpenManus/app/tool/mcp.py)
- **Description**: Integration with external MCP servers for extended tool capabilities
- **Features**: `MCPClientTool` for proxying tool calls to external MCP servers; `MCPClients` collection for managing multiple MCP server connections; support for both stdio and SSE transport mechanisms

## API Endpoints for Tool Access

### Browser Control & Discovery

- **Browser Session Manager**: [`OpenManus/app/api/browser_session_manager.py`](file:///home/thedoc/metagpt/OpenManus/app/api/browser_session_manager.py) - Maintains per-session state, diffs, tool bootstrap/reminder cadence, hint generation
- **Rotary Browser Proxy**: [`OpenManus/app/api/browser_proxy.py`](file:///home/thedoc/metagpt/OpenManus/app/api/browser_proxy.py) - Handles requests/responses between Metagpt and the session manager
- **Chrome DevTools Protocol Fetcher**: Embedded in the session manager—hydrates rotary + Qdrant when sandbox (DevTools at 9222) is available
- **Browser-Use API**: [`OpenManus/app/api/browser_use_api.py`](file:///home/thedoc/metagpt/OpenManus/app/api/browser_use_api.py) - High-level automation verbs (17 actions)
- **Visual Grounding**: [`OpenManus/app/api/visual_grounding.py`](file:///home/thedoc/metagpt/OpenManus/app/api/visual_grounding.py) - Annotated screenshots with element mapping

### Conversational Tools

- **Source**: [`OpenManus/app/api/conversational_chat.py`](file:///home/thedoc/metagpt/OpenManus/app/api/conversational_chat.py)
- **Description**: Natural language chat with tool-calling capability
- **Features**: Streaming responses with real-time tool execution; conversation history management

## UI Components for Tool Interaction

### Computer View Interface

- **Source**: [`manus_ui_frontend/src/components/ComputerView.jsx`](file:///home/thedoc/metagpt/manus_ui_frontend/src/components/ComputerView.jsx)
- **Description**: Tabbed interface for Editor, Terminal, and Browser views
- **Features**: Dynamic view switching based on agent actions; real-time display of tool outputs

### Terminal Interface

- **Source**: [`manus_ui_frontend/src/components/TerminalTab.jsx`](file:///home/thedoc/metagpt/manus_ui_frontend/src/components/TerminalTab.jsx)
- **Description**: WebSocket-based terminal interface with xterm.js integration
- **Features**: Shared terminal connection; search and theme support; auto-reconnection and error handling

### Browser Interface

- **Source**: [`manus_ui_frontend/src/components/BrowserTab.jsx`](file:///home/thedoc/metagpt/manus_ui_frontend/src/components/BrowserTab.jsx)
- **Description**: VNC screen integration for browser visualization
- **Features**: Real-time browser state display; connection status monitoring

### Code Editor Interface

- **Source**: [`manus_ui_frontend/src/components/EditorTab.jsx`](file:///home/thedoc/metagpt/manus_ui_frontend/src/components/EditorTab.jsx)
- **Description**: Monaco editor integration for code viewing
- **Features**: Read-only file display with syntax highlighting; dynamic file content updating

## Agent Workflow Components

### Agent Stream Management

- **Source**: [`manus_ui_frontend/src/hooks/useAgentStream.js`](file:///home/thedoc/metagpt/manus_ui_frontend/src/hooks/useAgentStream.js)
- **Description**: SSE connection for agent workflow events
- **Features**: Real-time plan step updating and file content display; approval workflow integration

### Session + State Intelligence

- **Source**: [`OpenManus/app/api/browser_session_manager.py`](file:///home/thedoc/metagpt/OpenManus/app/api/browser_session_manager.py)
- **Description**: Strategic scratchpad driving per-session memory, tool bootstrap cadence, smart diffs, and hints
- **Features**:
  - Thought/action logging for hierarchical reasoning alignment
  - URL + snapshot hashing for token-efficient diffs
  - Tool cadence: full schema on first call, reminder payloads afterward
  - Hint generator nudging the specialist toward next best actions
  - Hooks for DevTools discovery, recipe injection, and rotary/Qdrant synchronization


## Additional Tool Categories

### Planning Tools

- **Sequential Thinking Wrapper**: [`OpenManus/app/api/sequential_thinking_wrapper.py`](file:///home/thedoc/metagpt/OpenManus/app/api/sequential_thinking_wrapper.py)
- **Planning Tools**: [`OpenManus/app/tool/planning.py`](file:///home/thedoc/metagpt/OpenManus/app/tool/planning.py)

### Search Tools

- **Search Base**: [`OpenManus/app/tool/search/base.py`](file:///home/thedoc/metagpt/OpenManus/app/tool/search/base.py)
- **Various Search Providers**: Google, Bing, DuckDuckGo, Baidu implementations

### Sandbox Tools

- **Sandbox Browser Tool**: [`OpenManus/app/tool/sandbox/sb_browser_tool.py`](file:///home/thedoc/metagpt/OpenManus/app/tool/sandbox/sb_browser_tool.py)
- **Sandbox Files Tool**: [`OpenManus/app/tool/sandbox/sb_files_tool.py`](file:///home/thedoc/metagpt/OpenManus/app/tool/sandbox/sb_files_tool.py)
- **Sandbox Shell Tool**: [`OpenManus/app/tool/sandbox/sb_shell_tool.py`](file:///home/thedoc/metagpt/OpenManus/app/tool/sandbox/sb_shell_tool.py)

### Tool Vectorization & Caching

- **Embedding Model**: Qwen (768-dim) generates embeddings for every tool and recipe
- **Vector Store**: Qdrant collection `tools` with shared UUIDs for schema + recipe entries; metadata tags (`source`, `category`, `requires_target`, etc.) enable filtered search
- **Hot Cache**: Redis / in-process LRU to pin frequently used tool payloads for instant rotary access while Qdrant remains the source of truth
- **Neo4j Links**: Tool nodes maintain relations to knowledge graph entities (skills, APIs, workflows) for hybrid retrieval and reasoning alignment
