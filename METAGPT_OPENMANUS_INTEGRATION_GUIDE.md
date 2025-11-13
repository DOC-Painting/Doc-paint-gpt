# MetaGPT + OpenManus Integration Guide

## Overview

This integration wraps the MetaGPT Team workflow as the primary chat agent while delegating tool execution to OpenManus APIs. The system maintains backward compatibility with existing OpenManus functionality while adding MetaGPT's multi-agent orchestration capabilities.

### Integration Highlights

- MetaGPT `Team` workflow orchestrates conversations while OpenManus executes tools and persists state
- FastAPI wrapper streams design/build events with human approval gates for PRD → Architecture → ARD → Build
- `metagpt_tool_bridge.py` maps MetaGPT tool calls to OpenManus browser, terminal, code, search, embeddings, and sequential thinking endpoints
- Automatic configuration mirror keeps MetaGPT (`config/config2.yaml`) and OpenManus (`OpenManus/config/config.toml`) aligned on models: `deepseek-chat`, `qwen3-vl:4b`, and `nomic-embed-text:v1.5`
- Documentation, examples, and validation scripts (`validate_configs.py`, `test_configuration_sync.py`) ensure the wiring stays reproducible

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend UI   │────│  OpenManus API  │────│   MetaGPT Team  │
│  (Chat Interface│    │  (FastAPI)      │    │   (Wrapper)     │
│   + Terminal)   │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │                        │
                              ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │  Tool Bridge    │    │  OpenManus      │
                       │  (API Routing)  │    │  Tools          │
                       └─────────────────┘    └─────────────────┘
```

### Tooling Integration Map

| Tool Category | Origin | Routed Through | Endpoint(s) | Notes |
| --- | --- | --- | --- | --- |
| MetaGPT built-ins (analysis, planning) | MetaGPT Team agents | Wrapper coordination | n/a (internal) | Drives PRD → Architecture → ARD reasoning and approval flow |
| Browser automation, terminal, code ops, research | Native OpenManus services | `OpenManusToolBridge` | `/api/browser/*`, `/api/terminal`, `/api/code`, `/api/research` | Existing OpenManus capabilities reused without modification |
| Sequential thinking | MetaGPT sequential thinking tool | `OpenManusToolBridge` | `/api/sequential_thinking` | Wrapped as external tool so MetaGPT agents can request structured reasoning |
| Embedding + similarity search | New ToolBridge utilities | `OpenManusToolBridge` | `/api/embeddings`, `/api/search` | Provides `nomic-embed-text:v1.5` vector creation and hybrid retrieval |
| Configuration sync + validation | New integration utilities | `config_mirror.py`, `validate_configs.py`, `test_configuration_sync.py` | `config/config2.yaml`, `OpenManus/config/config.toml` | Keeps MetaGPT and OpenManus aligned on deepseek/qwen/nomic model set |

This breakdown highlights that the wrapper orchestrates MetaGPT native reasoning, routes tool requests to existing OpenManus APIs, and exposes additional Tool Bridge endpoints where needed.

## Core Components

### 1. MetaGPT OpenManus Wrapper (`metagpt_openmanus_wrapper.py`)

**Purpose**: Wraps MetaGPT Team workflow in FastAPI-friendly coroutines

**Key Features**:

- `MetaGPTOpenManusWrapper` - Main integration class
- Session management for multi-agent workflows
- LLM configuration synchronization between MetaGPT and OpenManus
- Invokes `ConfigMirror` to enforce canonical LLM, vision, and embedding settings on startup
- SSE streaming for real-time frontend updates
- Design phase: PRD → Architecture → ARD
- Build phase: Implementation using OpenManus tools

**Usage**:

```python
from metagpt_openmanus_wrapper import get_wrapper

wrapper = get_wrapper()

# Design phase only
async for event in wrapper.execute_design_phase(session_id, idea):
    process_event(event)

# Full workflow
async for event in wrapper.full_workflow(idea, session_id):
    process_event(event)
```

### 2. Tool Bridge (`metagpt_tool_bridge.py`)

**Purpose**: Routes MetaGPT tool expectations to OpenManus API calls

**Key Features**:

- `OpenManusToolBridge` - Async tool routing layer
- Support for browser (with vision LLM-backed screenshots), terminal, code, search, sequential thinking, and embeddings
- Response transformation between systems
- Error handling and fallback mechanisms
- Captures configured model set so downstream tools know current LLM + embedding capabilities

**Tool Mappings**:

```python
{
    "browser_navigate": "/api/browser/command",
    "browser_screenshot": "/api/browser/screenshot", 
    "terminal_execute": "/api/terminal",
    "code_edit": "/api/code",
    "web_search": "/api/research",
    "sequential_think": "/api/sequential_thinking"
}
```

### 3. Chat Endpoints (`OpenManus/app/api/metagpt_chat_endpoints.py`)

**Purpose**: FastAPI endpoints that integrate MetaGPT wrapper with OpenManus

**Available Endpoints**:

#### Design Phase Only

```bash
GET /api/metagpt/design-stream?idea=Create%20a%20task%20app
POST /api/metagpt/design
```

#### Full Workflow

```bash
GET /api/metagpt/full-stream?idea=Create%20a%20task%20app
POST /api/metagpt/full
```

#### Session Management Endpoints

```bash
GET /api/metagpt/sessions
GET /api/metagpt/sessions/{session_id}
DELETE /api/metagpt/sessions/{session_id}
```

#### Legacy Compatibility

```bash
GET /api/agent-stream-metagpt?idea=Create%20a%20task%20app
GET /api/metagpt-design-only?idea=Create%20a%20task%20app
```

### 4. Configuration Mirror (`config_mirror.py`)

**Purpose**: Bidirectional synchronization of LLM/vision/embedding settings between MetaGPT and OpenManus

**Key Features**:

- Canonical model set: `deepseek-chat`, `qwen3-vl:4b`, `nomic-embed-text:v1.5 (768D)`
- `--canonical` mode applies the baseline configuration; `--continuous` keeps files in sync on an interval
- Logs sync actions to `config_mirror.log` and surfaces issues before correcting them
- Called automatically by the wrapper during `_sync_llm_config`

### 5. Configuration Validation Utilities

- `validate_configs.py` – quick CLI validator for MetaGPT/OpenManus config files
- `test_configuration_sync.py` – async test to exercise wrapper sync and tool-bridge model declarations

## API Endpoints

| Endpoint | Method | Description |
| --- | --- | --- |
| `/api/metagpt/info` | GET | Integration metadata and usage summary |
| `/api/metagpt/design-stream` | GET | Streams PRD → Architecture → ARD events (design-only) |
| `/api/metagpt/full-stream` | GET | Streams complete workflow (design + build) |
| `/api/metagpt/design` | POST | Runs design phase and returns structured response |
| `/api/metagpt/full` | POST | Runs full workflow and returns structured response |
| `/api/metagpt/sessions` | GET | Lists active sessions |
| `/api/metagpt/sessions/{session_id}` | GET | Retrieves session status |
| `/api/metagpt/sessions/{session_id}` | DELETE | Cleans up session |
| `/api/metagpt/approve` | POST | Approves/denies workflow documents |
| `/api/agent-stream-metagpt` | GET | Backward-compatible streaming endpoint |
| `/api/metagpt-design-only` | GET | Legacy design-only stream |

## Workflow Phases

### Phase 1: Design (MetaGPT Team)

1. **ProductManager**: Creates comprehensive PRD
2. **Architect**: Designs system architecture
3. **Engineer2**: Creates implementation plan (ARD)
4. **Human Approval**: Required between each stage

### Phase 2: Build (OpenManus Tools)

1. **File Creation**: Generate code files based on ARD
2. **Setup Commands**: Run installation and configuration
3. **Testing**: Execute test suites and validation
4. **Deployment**: Finalize and deploy the project

## Frontend Integration

### Available Chat Hooks

The integration provides several chat endpoints that work with existing frontend:

#### 1. MetaGPT Design Stream

```javascript
const response = await fetch('/api/metagpt/design-stream?idea=Create%20a%20task%20app');
const reader = response.body.getReader();
```

#### 2. MetaGPT Full Stream

```javascript
const response = await fetch('/api/metagpt/full-stream?idea=Create%20a%20task%20app');
const reader = response.body.getReader();
```

#### 3. Research Chat (Enhanced)

```javascript
const response = await fetch('/api/chat/research?message=Research%20AI%20agents');
```

#### 4. Simple Research Chat

```javascript
const response = await fetch('/api/simple-research-chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: 'Research latest AI developments' })
});
```

### Event Types

The system streams these event types via SSE:

#### Design Phase Events

```json
{
    "type": "design_thought",
    "agent": "ProductManager",
    "content": "Analyzing requirements..."
}
```

```json
{
    "type": "file_update",
    "filename": "PRD.md", 
    "content": "# Product Requirements Document\n\n..."
}
```

```json
{
    "type": "approval_required",
    "stage": "prd",
    "document": "PRD.md",
    "approval_id": "session_prd"
}
```

#### Build Phase Events

```json
{
    "type": "build_thought",
    "agent": "Engineer2",
    "content": "Implementing main.py..."
}
```

```json
{
    "type": "command_execution", 
    "command": "pip install -r requirements.txt",
    "agent": "Engineer2"
}
```

## LLM Configuration

### Canonical Shared Configuration

Both MetaGPT and OpenManus use the same LLM configuration:

```yaml
# config/config2.yaml (mirrored via ConfigMirror)
llm:
  api_type: "openai"
  model: "deepseek-chat"
  base_url: "https://api.deepseek.com/v1"
  api_key: "${DEEPSEEK_API_KEY}"
  timeout: 120

vision_llm:
  api_type: "ollama"
  model: "qwen3-vl:4b"
  base_url: "http://localhost:11434/v1"
  api_key: "ollama"
  timeout: 45

embedding:
  api_type: "ollama"
  model: "nomic-embed-text:v1.5"
  base_url: "http://localhost:11434/v1"
  api_key: "ollama"
  dimensions: 768
  embed_batch_size: 100
```

### Synchronization

The wrapper automatically syncs configurations using the configuration mirror:

```python
def _sync_llm_config(self):
    from config_mirror import ConfigMirror

    mirror = ConfigMirror()
    mirror.run_once()

    openmanus_default = openmanus_config.llm.get("default")
    if openmanus_default:
        config.llm["model"] = openmanus_default.model
        config.llm["base_url"] = openmanus_default.base_url
        config.llm["api_key"] = openmanus_default.api_key
        # vision + embedding configs mirrored as well
```

### Validation Helpers

- `python validate_configs.py` – confirms both config files reference the canonical model set
- `python test_configuration_sync.py` – exercises wrapper sync + tool bridge configuration reporting

## Session Management

### Active Sessions

```python
wrapper = get_wrapper()
session_id = await wrapper.create_team_session(idea)

# Check status
status = await wrapper.get_session_status(session_id)

# Cleanup
await wrapper.cleanup_session(session_id)
```

### Session Context Details

Sessions are stored in memory with:

- Team instance and configuration
- Original project idea
- Creation timestamp
- Current status

## Error Handling

### Tool Execution Errors

```json
{
    "type": "error",
    "content": "Browser automation failed: Navigation timeout"
}
```

### API Errors

```json
{
    "success": false,
    "error": "Session not found",
    "code": 404
}
```

### LLM Errors

```json
{
    "type": "error", 
    "content": "LLM request timed out. Please check API configuration."
}
```

## Backward Compatibility

### Existing Endpoints

All existing OpenManus endpoints continue to work:

- `/api/research-chat` - Research conversations
- `/api/simple-research-chat` - Simple chat
- `/api/browser/*` - Browser automation
- `/api/terminal` - Terminal operations

### Gradual Migration

1. **Phase 1**: Add MetaGPT endpoints alongside existing ones
2. **Phase 2**: Update frontend to use new endpoints
3. **Phase 3**: Deprecate old endpoints (optional)

## Testing

### Unit Tests

```python
# Test MetaGPT wrapper
wrapper = get_wrapper()
session_id = await wrapper.create_team_session("Create a web app")

# Test tool bridge
async with OpenManusToolBridge() as bridge:
    result = await bridge.execute_tool("terminal_execute", {"command": "ls"})
```

### Integration Tests

```bash
# Test design phase
curl -X GET "http://localhost:8002/api/metagpt/design-stream?idea=Create%20a%20task%20app"

# Test full workflow  
curl -X GET "http://localhost:8002/api/metagpt/full-stream?idea=Create%20a%20task%20app"
```

### Frontend Testing

```javascript
// Test streaming response
const response = await fetch('/api/metagpt/full-stream?idea=Create%20a%20task%20app');
const reader = response.body.getReader();

while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    
    const event = JSON.parse(value);
    console.log('Received event:', event);
}
```

## Performance Considerations

### Async Operations

- All tool calls are asynchronous
- Concurrent execution when possible
- Proper session cleanup

### Resource Management

- Automatic session cleanup
- Connection pooling for HTTP requests
- Memory-efficient event streaming

### Scaling

- Stateless API design
- Session isolation
- Horizontal scaling support

## Security

### API Security

- Same CORS policies as OpenManus
- Session-based isolation
- Input validation on all endpoints

### LLM Security

- Shared API key management
- Rate limiting (configurable)
- Content filtering (configurable)

## Future Enhancements

### Planned Features

1. **Multi-project Support**: Handle multiple concurrent projects
2. **Advanced Approval Workflow**: Custom approval chains
3. **Tool Customization**: Add custom tools per project
4. **Performance Monitoring**: Detailed execution metrics
5. **Export Capabilities**: Download project artifacts

### Integration Opportunities

1. **Vector Databases**: Enhanced memory and context
2. **CI/CD Integration**: Automatic deployment workflows  
3. **Version Control**: Git integration for projects
4. **Cloud Providers**: Deploy to AWS/GCP/Azure

## Troubleshooting

### Common Issues

#### Session Not Found

```bash
# Check active sessions
curl http://localhost:8002/api/metagpt/sessions

# Create new session
curl -X POST http://localhost:8002/api/metagpt/design \
     -H "Content-Type: application/json" \
     -d '{"idea": "Create a web app"}'
```

#### LLM Configuration

```python
# Verify LLM config sync
from metagpt.config2 import config
from app.config import config as openmanus_config

print("MetaGPT LLM:", config.llm)
print("OpenManus LLM:", openmanus_config.llm)
```

#### Tool Bridge Errors

```python
# Test tool bridge directly
async with OpenManusToolBridge() as bridge:
    result = await bridge.execute_tool("terminal_execute", {"command": "echo test"})
    print("Bridge result:", result)
```

### Debug Mode
Enable debug logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Support

For issues or questions:
1. Check the logs in `/logs/api_server.log`
2. Verify LLM configuration
3. Test individual components
4. Review session status

## Conclusion

This integration successfully bridges MetaGPT's multi-agent workflow with OpenManus's tool ecosystem, providing a unified interface that combines:
- MetaGPT's sophisticated agent orchestration
- OpenManus's powerful tool execution capabilities
- Seamless frontend integration with backward compatibility
- Robust error handling and session management

The system maintains the strengths of both platforms while creating new possibilities for AI-powered development workflows.