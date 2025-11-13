
# OpenManus Architectural Document

## Overview

This document provides a comprehensive overview of the OpenManus system architecture, detailing the endpoints connected to the UI, the LLM endpoint, proxy endpoints for each module, tools needed for each module, and available tools that can be used with each module. It also documents the API rotary system parameters and implementation.

## 1. Endpoints Connected to the UI

The OpenManus system has several endpoints that are directly connected to the UI through the frontend application:

### Main API Endpoints:
1. **Agent Workflow Endpoint**: `/api/agent-stream` - Main SSE endpoint for agent workflows
2. **Terminal WebSocket**: `/api/terminal-ws` - Shared interactive terminal
3. **Browser VNC WebSocket**: `/api/browser/vnc-ws` - Browser visualization
4. **File System Endpoints**: 
   - `/api/files/tree` - Get file tree
   - `/api/files/list` - List files
   - `/api/files/read` - Read file content
   - `/api/files/write` - Write file content
5. **Chat Mode Endpoints**:
   - `/api/chat/research` - Research chat (SSE streaming)
   - `/api/simple-research-chat` - Simple research chat (POST)
   - `/api/chat/conversational` - Conversational chat

### Proxy Endpoints (Tool Discovery):
1. `/api/chat` - Lists all available programs
2. `/api/system_prompt` - System prompt access
3. `/api/browser-use` - Browser automation tool documentation
4. `/api/web_chromedev_tools` - Chrome DevTools documentation
5. `/api/terminal` - Terminal commands reference
6. `/api/code` - Code editor documentation
7. `/api/sequential_thinking` - Sequential thinking tool guide
8. Browser state endpoints:
   - `/api/browser/state/full` - Full browser state
   - `/api/browser/state/stream` - State stream
   - `/api/browser/state/metadata` - Page metadata
   - `/api/browser/state/elements` - Interactive elements
   - `/api/browser/annotated-screenshot` - Numbered screenshot
   - `/api/browser/vision-context` - Visual + semantic context

## 2. Endpoint Called by the LLM

The LLM primarily calls the **`/api/browser/execute`** endpoint for browser operations. This is the unified browser control endpoint that provides access to both high-level browser-use tools and low-level Chrome DevTools Protocol (CDP) tools.

Additionally, the LLM can call:
- **`/api/terminal-ws`** - For terminal command execution through WebSocket
- **Various proxy endpoints** - To get information about available tools and system capabilities

The system prompt explicitly states: "**POST /api/browser/execute** - Send your action, get back: available tools + execution result + browser state"

## 3. Proxy Endpoints for Each Module

### Terminal Module
- **Endpoint**: `/api/terminal`
- **Source**: `OpenManus/app/api/terminal_api.py`
- **Description**: Provides access to the shared interactive shell running inside the sandbox container
- **Features**: Execute bash commands, manage files under /workspace, invoke external APIs via curl and other CLI tools

### Browser-Use Module
- **Endpoint**: `/api/browser-use`
- **Source**: `OpenManus/app/api/browser_use_api.py`
- **Description**: High-level browser automation tool for research and web interaction
- **Features**: Navigate websites, extract data, fill forms, research automation with 17 high-level actions

### Chrome DevTools MCP Module
- **Endpoint**: `/api/browser/execute` (with helper GET endpoints)
- **Source**: `OpenManus/app/api/browser_proxy.py`
- **Description**: Unified browser control endpoint with session management and 27 low-level browser tools
- **Features**: Fine-grained browser control, network inspection, performance monitoring, structural snapshot diffing

### Sequential Thinking Module
- **Endpoint**: `/api/sequential_thinking`
- **Source**: `OpenManus/app/api/sequential_thinking_api.py`
- **Description**: Dynamic reasoning system for complex multi-step tasks
- **Features**: Context preservation, error prevention, progress tracking, revision capability

### Code Editor Module
- **Endpoint**: `/api/code`
- **Source**: `OpenManus/app/api/code_api.py`
- **Description**: Development editor for writing and managing code after documentation/PRD phase
- **Features**: File creation/editing, multi-language support, syntax highlighting, git integration

### System Prompt Module
- **Endpoint**: `/api/system_prompt`
- **Source**: `OpenManus/app/api/system_prompt.py`
- **Description**: Provides the agent's system prompt with identity, philosophy, and capabilities overview
- **Features**: Identity management, capability documentation, ethical guidelines

## 4. Tools Needed to Use Each Module

### Terminal Module
- **Required Tools**: 
  - Shared Docker container with Ubuntu base
  - WebSocket connection for real-time terminal interaction
  - File system access under /workspace
- **Key Capabilities**:
  - Execute bash commands
  - Manage files and directories
  - Install packages and dependencies
  - Run scripts and applications

### Browser-Use Module
- **Required Tools**:
  - Browser automation framework (browser-use library)
  - Vision model (qwen3-vl:4b) for screenshot analysis
  - 17 high-level browser actions (go_to_url, click_element, input_text, etc.)
- **Key Capabilities**:
  - Navigate websites
  - Extract data
  - Fill forms
  - Web search and research automation

### Chrome DevTools MCP Module
- **Required Tools**:
  - Chrome browser with DevTools Protocol enabled
  - MCP server integration (chrome-devtools-mcp)
  - 27 low-level browser tools
- **Key Capabilities**:
  - Fine-grained browser control
  - Network inspection
  - Performance monitoring
  - JavaScript execution
  - Element interaction

### Sequential Thinking Module
- **Required Tools**:
  - Session management for tracking thought chains
  - JSON storage for thought history
  - Context preservation mechanisms
- **Key Capabilities**:
  - Multi-step reasoning
  - Self-correction and revision
  - Progress tracking
  - Context preservation

### Code Editor Module
- **Required Tools**:
  - File system access
  - Syntax highlighting engine
  - Language support modules
  - Git integration tools
- **Key Capabilities**:
  - File creation and editing
  - Multi-language support
  - Code formatting
  - Version control integration

## 5. Available Tools That Could Be Used with Each Module

### Terminal Module Integration
- **Browser Integration**: Can execute curl commands to test web APIs
- **Code Editor Integration**: Can create, modify, and run code files
- **Sequential Thinking Integration**: Can execute commands as part of reasoning steps

### Browser-Use Module Integration
- **Terminal Integration**: Can use terminal for API testing and data processing
- **Code Editor Integration**: Can analyze and interact with web-based code examples
- **Sequential Thinking Integration**: Can break down complex web research tasks

### Chrome DevTools MCP Module Integration
- **Terminal Integration**: Can inspect network requests and execute JavaScript
- **Code Editor Integration**: Can debug and analyze web applications
- **Sequential Thinking Integration**: Can perform detailed browser state analysis

### Sequential Thinking Module Integration
- **All Other Modules**: Can be used to plan and structure complex tasks across all domains
- **Browser Integration**: Can plan complex web research workflows
- **Terminal Integration**: Can structure complex command sequences

### Code Editor Module Integration
- **Terminal Integration**: Can write and execute code
- **Browser Integration**: Can create and test web applications
- **Sequential Thinking Integration**: Can plan code architecture and implementation

## 6. API Rotary System

### Parameters Needed for the API Rotary System

The API rotary system requires the following parameters for each module:

1. **Module Identifier**
   - Unique name for the module
   - Version information
   - Category (terminal, browser, code, etc.)

2. **Endpoint Configuration**
   - Primary endpoint URL
   - HTTP method (GET, POST, PUT, DELETE)
   - Authentication requirements
   - Request/response format

3. **Tool Metadata**
   - Tool name and description
   - Required parameters schema
   - Usage examples
   - Error handling patterns

4. **Integration Points**
   - Related modules that can interact
   - Data flow patterns
   - Dependency relationships

5. **Performance Parameters**
   - Timeout settings
   - Retry policies
   - Rate limiting configuration
   - Caching strategies

### Code Needed for the API Rotary System

Each module proxy endpoint should include the following code structure:

```python
# Standard API rotary system implementation for each module proxy

class ModuleProxy:
    def __init__(self, module_name, endpoint_url, description=""):
        self.module_name = module_name
        self.endpoint_url = endpoint_url
        self.description = description
        self.tools = []
        self.integration_points = []
        
    async def get_available_tools(self):
        """
        Return all available tools for this module
        This is the core of the API rotary system - providing tool discovery
        """
        return {
            "module": self.module_name,
            "description": self.description,
            "endpoint": self.endpoint_url,
            "tools": self.tools,
            "integration_points": self.integration_points
        
    async def execute_tool(self, tool_name, parameters):
        """
        Execute a specific tool with given parameters
        This enables the API rotary system to actually use the tools
        """
        # Implementation would depend on the specific tool
        pass
        
    async def get_module_status(self):
        """
        Return current status of the module
        Part of the API rotary system for monitoring
        """
        return {
            "module": self.module_name,
            "status": "active",
            "endpoint": self.endpoint_url,
            "last_updated": "2025-11-02T12:00:00Z"
        }

# Tool Catalog for the API Rotary System

The API rotary system maintains a comprehensive tool catalog that allows modules to discover and use available tools. Each tool in the catalog includes:

## Tool Catalog Structure

1. **Tool Identifier**
   - Unique tool name
   - Module association
   - Version information

2. **Tool Metadata**
   - Detailed description
   - Required parameters with types
   - Optional parameters with defaults
   - Return value specifications

3. **Execution Information**
   - Endpoint for tool execution
   - HTTP method requirements
   - Authentication details
   - Rate limiting information

4. **Integration Data**
   - Compatible modules
   - Dependency requirements
   - Conflict warnings

## Example Tool Catalog Entry

```json
{
  "tool_name": "browser_navigate",
  "module": "browser-use",
  "version": "1.0",
  "description": "Navigate to a specified URL",
  "parameters": {
    "url": {
      "type": "string",
      "required": true,
      "description": "The URL to navigate to"
    },
    "wait_for_load": {
      "type": "boolean",
      "required": false,
      "default": true,
      "description": "Whether to wait for page to fully load"
    }
  },
  "returns": {
    "type": "object",
    "description": "Navigation result with page information"
  },
  "endpoint": "/api/browser/execute",
  "method": "POST",
  "integration_points": ["terminal", "code-editor", "sequential-thinking"]
}
```

## API Rotary System Workflow

1. **Discovery Phase**: Modules query the tool catalog to find available tools
2. **Planning Phase**: LLM selects appropriate tools based on task requirements
3. **Execution Phase**: Tools are executed through their respective endpoints
4. **Monitoring Phase**: Results and status are tracked through the API rotary system
5. **Feedback Phase**: Performance data is collected to optimize future tool selection

This system enables seamless integration between different modules and provides a consistent interface for tool discovery and execution across the entire OpenManus platform.
        }

# OpenManus Architectural Document

## Overview

This document provides a comprehensive overview of the OpenManus system architecture, detailing the endpoints connected to the UI, the LLM endpoint, proxy endpoints for each module, tools needed for each module, and available tools that can be used with each module. It also documents the API rotary system parameters and implementation.


## 1. Endpoints Connected to the UI

    async def execute_tool(self, tool_name, parameters):
        """
        Execute a specific tool with given parameters
        This enables the API rotary system to actually use the tools
        """
        # Implementation would depend on the specific tool
        pass
        
    async def get_module_status(self):
        """
        Return current status of the module
        Part of the API rotary system for monitoring
        """
        return {
            "module": self.module_name,
            "status": "active",
            "endpoint": self.endpoint_url,
            "last_updated": "2025-11-02T12:00:00Z"
        }

# Tool Catalog for the API Rotary System

The API rotary system maintains a comprehensive tool catalog that allows modules to discover and use available tools. Each tool in the catalog includes:

## Tool Catalog Structure

1. **Tool Identifier**
   - Unique tool name
   - Module association
   - Version information

2. **Tool Metadata**
   - Detailed description
   - Required parameters with types
   - Optional parameters with defaults
   - Return value specifications

3. **Execution Information**
   - Endpoint for tool execution
   - HTTP method requirements
   - Authentication details
   - Rate limiting information

4. **Integration Data**
   - Compatible modules
   - Dependency requirements
   - Conflict warnings

## Example Tool Catalog Entry

```json
{
  "tool_name": "browser_navigate",
  "module": "browser-use",
  "version": "1.0",
  "description": "Navigate to a specified URL",
  "parameters": {
    "url": {
      "type": "string",
      "required": true,
      "description": "The URL to navigate to"
    },
    "wait_for_load": {
      "type": "boolean",
      "required": false,
      "default": true,
      "description": "Whether to wait for page to fully load"
    }
  },
  "returns": {
    "type": "object",
    "description": "Navigation result with page information"
  },
  "endpoint": "/api/browser/execute",
  "method": "POST",
  "integration_points": ["terminal", "code-editor", "sequential-thinking"]
}
```

## API Rotary System Workflow

1. **Discovery Phase**: Modules query the tool catalog to find available tools
2. **Planning Phase**: LLM selects appropriate tools based on task requirements
3. **Execution Phase**: Tools are executed through their respective endpoints
4. **Monitoring Phase**: Results and status are tracked through the API rotary system
5. **Feedback Phase**: Performance data is collected to optimize future tool selection

This system enables seamless integration between different modules and provides a consistent interface for tool discovery and execution across the entire OpenManus platform.

## Conclusion

The OpenManus architecture is designed to provide a flexible and extensible platform for AI agents to interact with various tools and systems. The API rotary system serves as the central mechanism for tool discovery and execution, enabling seamless integration between different modules while maintaining a consistent interface for the LLM to interact with the system.

The modular design allows for easy addition of new capabilities while maintaining clear separation of concerns between different components. The proxy endpoints provide essential metadata to the LLM, enabling it to make informed decisions about which tools to use for specific tasks.
The OpenManus system has several endpoints that are directly connected to the UI through the frontend application:

### Main API Endpoints:
1. **Agent Workflow Endpoint**: `/api/agent-stream` - Main SSE endpoint for agent workflows
2. **Terminal WebSocket**: `/api/terminal-ws` - Shared interactive terminal
3. **Browser VNC WebSocket**: `/api/browser/vnc-ws` - Browser visualization
4. **File System Endpoints**: 
   - `/api/files/tree` - Get file tree
   - `/api/files/list` - List files
   - `/api/files/read` - Read file content
   - `/api/files/write` - Write file content
5. **Chat Mode Endpoints**:
   - `/api/chat/research` - Research chat (SSE streaming)
   - `/api/simple-research-chat` - Simple research chat (POST)
   - `/api/chat/conversational` - Conversational chat

### Proxy Endpoints (Tool Discovery):
1. `/api/chat` - Lists all available programs
2. `/api/system_prompt` - System prompt access
3. `/api/browser-use` - Browser automation tool documentation
4. `/api/web_chromedev_tools` - Chrome DevTools documentation
5. `/api/terminal` - Terminal commands reference
6. `/api/code` - Code editor documentation
7. `/api/sequential_thinking` - Sequential thinking tool guide
8. Browser state endpoints:
   - `/api/browser/state/full` - Full browser state
   - `/api/browser/state/stream` - State stream
   - `/api/browser/state/metadata` - Page metadata
   - `/api/browser/state/elements` - Interactive elements
   - `/api/browser/annotated-screenshot` - Numbered screenshot
   - `/api/browser/vision-context` - Visual + semantic context

## 2. Endpoint Called by the LLM

The LLM primarily calls the **`/api/browser/execute`** endpoint for browser operations. This is the unified browser control endpoint that provides access to both high-level browser-use tools and low-level Chrome DevTools Protocol (CDP) tools.

Additionally, the LLM can call:
- **`/api/terminal-ws`** - For terminal command execution through WebSocket
- **Various proxy endpoints** - To get information about available tools and system capabilities

The system prompt explicitly states: "**POST /api/browser/execute** - Send your action, get back: available tools + execution result + browser state"

## 3. Proxy Endpoints for Each Module

### Terminal Module
- **Endpoint**: `/api/terminal`
- **Source**: `OpenManus/app/api/terminal_api.py`
- **Description**: Provides access to the shared interactive shell running inside the sandbox container
- **Features**: Execute bash commands, manage files under /workspace, invoke external APIs via curl and other CLI tools

### Browser-Use Module
- **Endpoint**: `/api/browser-use`
- **Source**: `OpenManus/app/api/browser_use_api.py`
- **Description**: High-level browser automation tool for research and web interaction
- **Features**: Navigate websites, extract data, fill forms, research automation with 17 high-level actions

### Chrome DevTools MCP Module
- **Endpoint**: `/api/browser/execute` (with helper GET endpoints)
- **Source**: `OpenManus/app/api/browser_proxy.py`
- **Description**: Unified browser control endpoint with session management and 27 low-level browser tools
- **Features**: Fine-grained browser control, network inspection, performance monitoring, structural snapshot diffing

### Sequential Thinking Module
- **Endpoint**: `/api/sequential_thinking`
- **Source**: `OpenManus/app/api/sequential_thinking_api.py`
- **Description**: Dynamic reasoning system for complex multi-step tasks
- **Features**: Context preservation, error prevention, progress tracking, revision capability

### Code Editor Module
- **Endpoint**: `/api/code`
- **Source**: `OpenManus/app/api/code_api.py`
- **Description**: Development editor for writing and managing code after documentation/PRD phase
- **Features**: File creation/editing, multi-language support, syntax highlighting, git integration

### System Prompt Module
- **Endpoint**: `/api/system_prompt`
- **Source**: `OpenManus/app/api/system_prompt.py`
- **Description**: Provides the agent's system prompt with identity, philosophy, and capabilities overview
- **Features**: Identity management, capability documentation, ethical guidelines

## 4. Tools Needed to Use Each Module

### Terminal Module
- **Required Tools**: 
  - Shared Docker container with Ubuntu base
  - WebSocket connection for real-time terminal interaction
  - File system access under /workspace
- **Key Capabilities**:
  - Execute bash commands
  - Manage files and directories
  - Install packages and dependencies
  - Run scripts and applications

### Browser-Use Module
- **Required Tools**:
  - Browser automation framework (browser-use library)
  - Vision model (qwen3-vl:4b) for screenshot analysis
  - 17 high-level browser actions (go_to_url, click_element, input_text, etc.)
- **Key Capabilities**:
  - Navigate websites
  - Extract data
  - Fill forms
  - Web search and research automation

### Chrome DevTools MCP Module
- **Required Tools**:
  - Chrome browser with DevTools Protocol enabled
  - MCP server integration (chrome-devtools-mcp)
  - 27 low-level browser tools
- **Key Capabilities**:
  - Fine-grained browser control
  - Network inspection
  - Performance monitoring
  - JavaScript execution
  - Element interaction

### Sequential Thinking Module
- **Required Tools**:
  - Session management for tracking thought chains
  - JSON storage for thought history
  - Context preservation mechanisms
- **Key Capabilities**:
  - Multi-step reasoning
  - Self-correction and revision
  - Progress tracking
  - Context preservation

### Code Editor Module
- **Required Tools**:
  - File system access
  - Syntax highlighting engine
  - Language support modules
  - Git integration tools
- **Key Capabilities**:
  - File creation and editing
  - Multi-language support
  - Code formatting
  - Version control integration

## 5. Available Tools That Could Be Used with Each Module

### Terminal Module Integration
*** filesystem commands
- **Browser Integration**: Can execute curl commands to test web APIs
- **Code Editor Integration**: Can create, modify, and run code files
- **Sequential Thinking Integration**: Can execute commands as part of reasoning steps

### Browser-Use Module Integration (located in normal chat for research purposes)
- **Terminal Integration**: Can use terminal for API testing and data processing
- **Code Editor Integration**: Can analyze and interact with web-based code examples
- **Sequential Thinking Integration**: Can break down complex web research tasks

### Chrome DevTools MCP Module Integration (located in Browser section of Ui this is connected to a different browser than "browser-use" and is operated by the AI through the endpoint)
- **Terminal Integration**: Can inspect network requests and execute JavaScript
- **Code Editor Integration**: Can debug and analyze web applications
- **Sequential Thinking Integration**: Can perform detailed browser state analysis

### Sequential Thinking Module Integration
- **All Other Modules**: Can be used to plan and structure complex tasks across all domains
- **Browser Integration**: Can plan complex web research workflows
- **Terminal Integration**: Can structure complex command sequences

### Code Editor Module Integration
- **Terminal Integration**: Can write and execute code
- **Browser Integration**: Can create and test web applications
- **Sequential Thinking Integration**: Can plan code architecture and implementation

## 6. API Rotary System

### Parameters Needed for the API Rotary System

The API rotary system requires the following parameters for each module:

1. **Module Identifier**
   - Unique name for the module
   - Version information
   - Category (terminal, browser, code, etc.)

2. **Endpoint Configuration**
   - Primary endpoint URL
   - HTTP method (GET, POST, PUT, DELETE)
   - Authentication requirements
   - Request/response format

3. **Tool Metadata**
   - Tool name and description
   - Required parameters schema
   - Usage examples
   - Error handling patterns

4. **Integration Points**
   - Related modules that can interact
   - Data flow patterns
   - Dependency relationships

5. **Performance Parameters**
   - Timeout settings
   - Retry policies
   - Rate limiting configuration
   - Caching strategies

### Code Needed for the API Rotary System

Each module proxy endpoint should include the following code structure:

```python
# Standard API rotary system implementation for each module proxy

class ModuleProxy:
    def __init__(self, module_name, endpoint_url, description=""):
        self.module_name = module_name
        self.endpoint_url = endpoint_url
        self.description = description
        self.tools = []
        self.integration_points = []
        
    async def get_available_tools(self):
        """
        Return all available tools for this module
        This is the core of the API rotary system - providing tool discovery
        """
        return {
            "module": self.module_name,
            "description": self.description,
            "endpoint": self.endpoint_url,
            "tools": self.tools,
            "integration_points": self.integration_points
        }
        
   
