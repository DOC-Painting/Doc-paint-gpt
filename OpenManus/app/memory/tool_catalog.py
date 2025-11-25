from __future__ import annotations

"""OpenManus tool catalogue and vector storage guide.

The ``_TOOL_CATALOG`` list below is the canonical payload we persist to the
vector database and expose over the proxy APIs. Use the following workflow when
mirroring these tools into Qdrant (or any other vector store):

1. **Embedding** – Only embed the human-readable ``description`` field. The
   current pipeline uses the 768-dimension Nomic embedder, so every vector must
   be length 768.
2. **Collection schema** – Create or reuse a Qdrant collection sized to 768 with
   cosine distance. Optional HNSW/quantization tuning may be applied. Example::

       client.recreate_collection(
           collection_name="openmanus_tools",
           vectors_config=VectorParams(size=768, distance=Distance.COSINE),
           hnsw_config=HnswConfig(m=16, ef_construct=100),
           quantization_config=QuantizationConfig(binary=False),
       )

3. **Payload contract** – Store the entire ``ToolEntry`` (uuid, name,
   description, module, proxy_ids, parameters, example). This is the document
   returned to callers after a vector lookup.
4. **Upsert flow** – Embed, wrap, and persist the tool in one step::

       vector = embed(tool["description"])  # -> list[float] length 768
       point = PointStruct(id=str(uuid.uuid4()), vector=vector, payload=tool)
       client.upsert(collection_name="openmanus_tools", points=[point], wait=True)

Downstream services query by UUID, name, module, or proxy ID to recover the full
tool definition and route calls appropriately.
"""

from copy import deepcopy
from typing import Dict, List, Optional

ToolEntry = Dict[str, object]


import uuid

_TOOL_CATALOG: List[ToolEntry] = [
    # === BROWSER AUTOMATION TOOLS ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "browser_use",
        "module": "browser",
        "description": "A powerful browser automation tool that allows interaction with web pages through various actions. Provides commands for controlling a browser session, navigating web pages, and extracting information. Use this when you need to browse websites, fill forms, click buttons, extract content, or perform web searches.",
        "proxy_ids": ["browser", "cdp", "browser_use"],
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "go_to_url", "click_element", "input_text", "scroll_down", "scroll_up",
                        "scroll_to_text", "send_keys", "get_dropdown_options", "select_dropdown_option",
                        "go_back", "web_search", "wait", "extract_content", "switch_tab",
                        "open_tab", "close_tab", "execute_js"
                    ],
                    "description": "The browser action to perform"
                },
                "url": {"type": "string", "description": "URL for 'go_to_url' or 'open_tab' actions"},
                "index": {"type": "integer", "description": "Element index for click or input actions"},
                "text": {"type": "string", "description": "Text for input action or search query"},
                "scroll_amount": {"type": "integer", "description": "Pixels to scroll (positive for down, negative for up)"},
                "tab_id": {"type": "integer", "description": "Tab ID for 'switch_tab' action"},
                "query": {"type": "string", "description": "Search query for 'web_search' action"},
                "goal": {"type": "string", "description": "Extraction goal for 'extract_content' action"},
                "keys": {"type": "string", "description": "Keys to send for 'send_keys' action"},
                "seconds": {"type": "integer", "description": "Seconds to wait for 'wait' action"},
                "js_code": {"type": "string", "description": "JavaScript code to execute for 'execute_js' action"}
            },
            "required": ["action"]
        },
        "example": {
            "tool_name": "browser_use",
            "params": {
                "action": "go_to_url",
                "url": "https://www.example.com"
            }
        }
    },

    # === TERMINAL/CLI TOOLS ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "bash",
        "module": "terminal",
        "description": "Execute a bash command in the terminal. Long running commands should be run in the background. Interactive commands can be sent via STDIN. For timeout issues, retry running the command in the background.",
        "proxy_ids": ["terminal", "bash", "cli"],
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The bash command to execute. Can be empty to view additional logs when previous exit code is -1. Can be 'ctrl+c' to interrupt the currently running process."
                }
            },
            "required": ["command"]
        },
        "example": {
            "tool_name": "bash",
            "params": {
                "command": "ls -la /workspace"
            }
        }
    },

    # === FILE OPERATIONS TOOLS ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "str_replace_editor",
        "module": "file_editor",
        "description": "Custom editing tool for viewing, creating and editing files. State is persistent across command calls. Supports viewing files/directories, creating files, string replacement, insertion, and undo operations. For string replacement, old_str must match exactly one or more consecutive lines.",
        "proxy_ids": ["file_editor", "filesystem", "code_editor"],
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "enum": ["view", "create", "str_replace", "insert", "undo_edit"],
                    "description": "The commands to run. Allowed options are: 'view', 'create', 'str_replace', 'insert', 'undo_edit'."
                },
                "path": {
                    "type": "string",
                    "description": "Absolute path to file or directory."
                },
                "file_text": {
                    "type": "string",
                    "description": "Required parameter of 'create' command, with the content of the file to be created."
                },
                "old_str": {
                    "type": "string",
                    "description": "Required parameter of 'str_replace' command containing the string in 'path' to replace."
                },
                "new_str": {
                    "type": "string",
                    "description": "Optional parameter of 'str_replace' command. Required parameter of 'insert' command containing the string to insert."
                },
                "insert_line": {
                    "type": "integer",
                    "description": "Required parameter of 'insert' command. The 'new_str' will be inserted AFTER the line 'insert_line' of 'path'."
                },
                "view_range": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Optional parameter of 'view' command when 'path' points to a file. Shows lines in the indicated range [start_line, end_line]."
                }
            },
            "required": ["command", "path"]
        },
        "example": {
            "tool_name": "str_replace_editor",
            "params": {
                "command": "view",
                "path": "/workspace/example.py"
            }
        }
    },

    # === CODE EXECUTION TOOLS ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "python_execute",
        "module": "code_execution",
        "description": "Executes Python code string with timeout and safety restrictions. Note: Only print outputs are visible, function return values are not captured. Use print statements to see results.",
        "proxy_ids": ["code_execution", "python", "programming"],
        "parameters": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "The Python code to execute."
                }
            },
            "required": ["code"]
        },
        "example": {
            "tool_name": "python_execute",
            "params": {
                "code": "print('Hello World')\nresult = 2 + 2\nprint(f'Result: {result}')"
            }
        }
    },

    # === WEB SEARCH TOOLS ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "web_search",
        "module": "web_search",
        "description": "Search the web for real-time information about any topic. Returns comprehensive search results with relevant information, URLs, titles, and descriptions. If the primary search engine fails, it automatically falls back to alternative engines.",
        "proxy_ids": ["web_search", "search", "research"],
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "(required) The search query to submit to the search engine."
                },
                "num_results": {
                    "type": "integer",
                    "description": "(optional) The number of search results to return. Default is 5.",
                    "default": 5
                },
                "lang": {
                    "type": "string",
                    "description": "(optional) Language code for search results (default: en).",
                    "default": "en"
                },
                "country": {
                    "type": "string",
                    "description": "(optional) Country code for search results (default: us).",
                    "default": "us"
                },
                "fetch_content": {
                    "type": "boolean",
                    "description": "(optional) Whether to fetch full content from result pages. Default is false.",
                    "default": False
                }
            },
            "required": ["query"]
        },
        "example": {
            "tool_name": "web_search",
            "params": {
                "query": "Python web development frameworks 2024",
                "num_results": 5,
                "fetch_content": True
            }
        }
    },

    # === MCP INTEGRATION TOOLS ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "mcp",
        "module": "mcp",
        "description": "MCP client tools for server interaction. Provides proxy access to tools available on connected MCP (Model Context Protocol) servers. Supports both SSE and stdio transport mechanisms for server communication.",
        "proxy_ids": ["mcp", "server_integration", "external_tools"],
        "parameters": {
            "type": "object",
            "properties": {
                "server_url": {
                    "type": "string",
                    "description": "MCP server URL for SSE connection (for connect_sse operation)"
                },
                "command": {
                    "type": "string",
                    "description": "Server command for stdio connection (for connect_stdio operation)"
                },
                "args": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Arguments for stdio server command"
                },
                "server_id": {
                    "type": "string",
                    "description": "Optional server identifier for connection management"
                },
                "tool_name": {
                    "type": "string",
                    "description": "Name of the MCP tool to execute"
                },
                "tool_params": {
                    "type": "object",
                    "description": "Parameters to pass to the MCP tool"
                }
            }
        },
        "example": {
            "tool_name": "mcp",
            "params": {
                "server_url": "http://localhost:3000/sse",
                "tool_name": "github.list_repos",
                "tool_params": {"owner": "microsoft"}
            }
        }
    },

    # === TERMINAL COMMANDS REFERENCE ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "terminal_commands",
        "module": "terminal",
        "description": "Reference of terminal commands available in the sandbox environment. Shows pre-installed tools and commands available via installation. Includes filesystem operations, development environment, Python/Node.js development, browser automation, file editors, system monitoring, data processing, and more.",
        "proxy_ids": ["terminal", "help", "reference"],
        "parameters": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "enum": ["filesystem", "development", "python", "nodejs", "browser", "editors", "monitoring", "data", "git", "compression", "installable"],
                    "description": "Filter commands by category"
                },
                "installed_only": {
                    "type": "boolean",
                    "description": "Show only pre-installed commands (not requiring installation)",
                    "default": True
                }
            }
        },
        "example": {
            "tool_name": "terminal_commands",
            "params": {
                "category": "filesystem",
                "installed_only": True
            }
        }
    },

    # === COMPUTER USE TOOLS ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "computer_use",
        "module": "computer",
        "description": "A comprehensive computer automation tool that allows interaction with the desktop environment. Provides commands for controlling mouse, keyboard, and taking screenshots. Supports mouse control (move, click, drag, scroll), keyboard input (type text, press keys), screenshots, and waiting capabilities.",
        "proxy_ids": ["computer", "gui", "desktop"],
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["move_to", "click", "scroll", "typing", "press", "wait", "mouse_down", "mouse_up", "drag_to", "hotkey", "screenshot"],
                    "description": "The computer action to perform"
                },
                "x": {"type": "number", "description": "X coordinate for mouse actions"},
                "y": {"type": "number", "description": "Y coordinate for mouse actions"},
                "button": {
                    "type": "string",
                    "enum": ["left", "right", "middle"],
                    "description": "Mouse button for click/drag actions",
                    "default": "left"
                },
                "num_clicks": {
                    "type": "integer",
                    "enum": [1, 2, 3],
                    "description": "Number of clicks",
                    "default": 1
                },
                "amount": {
                    "type": "integer",
                    "description": "Scroll amount (positive for up, negative for down)",
                    "minimum": -10,
                    "maximum": 10
                },
                "text": {"type": "string", "description": "Text to type"},
                "key": {
                    "type": "string",
                    "description": "Key to press"
                },
                "keys": {
                    "type": "string",
                    "description": "Key combination to press"
                },
                "duration": {
                    "type": "number",
                    "description": "Duration in seconds to wait",
                    "default": 0.5
                }
            },
            "required": ["action"]
        },
        "example": {
            "tool_name": "computer_use",
            "params": {
                "action": "click",
                "x": 100,
                "y": 200,
                "button": "left",
                "num_clicks": 1
            }
        }
    },

    # === CRAWL4AI WEB EXTRACTION ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "crawl4ai",
        "module": "web_crawler",
        "description": "Web extraction tool for extracting content from the DOM and converting it to markdown format. Use this tool to extract text, links, and structured content from web pages after they've been loaded. Works by parsing the DOM and converting HTML to clean markdown.",
        "proxy_ids": ["web_crawler", "crawl", "data_extraction"],
        "parameters": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL to crawl and extract content from"
                },
                "schema": {
                    "type": "object",
                    "description": "JSON schema for structured data extraction"
                },
                "css_selectors": {
                    "type": "object",
                    "description": "CSS selectors for custom content extraction"
                },
                "js_enabled": {
                    "type": "boolean",
                    "description": "Enable JavaScript execution for dynamic content",
                    "default": True
                }
            },
            "required": ["url"]
        },
        "example": {
            "tool_name": "crawl4ai",
            "params": {
                "url": "https://example.com",
                "js_enabled": True
            }
        }
    },

    # === PLANNING AND ORCHESTRATION ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "planning",
        "module": "planning",
        "description": "A planning tool that allows the agent to create and manage plans for solving complex tasks. Supports creating, updating, listing, and tracking plan steps.",
        "proxy_ids": ["planning", "orchestration", "workflow", "todo"],
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "enum": ["create", "update", "list", "get", "set_active", "mark_step", "delete"],
                    "description": "The command to execute."
                },
                "plan_id": {
                    "type": "string",
                    "description": "Unique identifier for the plan."
                },
                "title": {
                    "type": "string",
                    "description": "Title for the plan."
                },
                "steps": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of plan steps."
                },
                "step_index": {
                    "type": "integer",
                    "description": "Index of the step to update (0-based)."
                },
                "step_status": {
                    "type": "string",
                    "enum": ["not_started", "in_progress", "completed", "blocked"],
                    "description": "Status to set for a step."
                },
                "step_notes": {
                    "type": "string",
                    "description": "Additional notes for a step."
                }
            },
            "required": ["command"]
        },
        "example": {
            "tool_name": "planning",
            "params": {
                "command": "create",
                "plan_id": "plan_001",
                "title": "Development Plan",
                "steps": ["Setup", "Develop", "Test"]
            }
        }
    },

    # === STRATEGIC PLANNING TOOL ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "planning_tool",
        "module": "planning",
        "description": "Research planning and strategy management tool. Provides capabilities for research plan generation, task decomposition, strategy optimization, and progress tracking.",
        "proxy_ids": ["planning", "strategy", "research_plan"],
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["create_plan", "update_plan", "validate_progress", "optimize_strategy"],
                    "description": "The planning action to perform"
                },
                "task_description": {
                    "type": "string",
                    "description": "Description of the research task"
                },
                "research_type": {
                    "type": "string",
                    "enum": ["web", "data", "code", "visual", "comprehensive"],
                    "description": "Type of research to conduct"
                },
                "current_plan": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Existing plan to update or build upon"
                },
                "progress_context": {
                    "type": "object",
                    "description": "Current progress and context information"
                }
            },
            "required": ["action"]
        },
        "example": {
            "tool_name": "planning_tool",
            "params": {
                "action": "create_plan",
                "task_description": "Research the latest advancements in quantum computing",
                "research_type": "comprehensive"
            }
        }
    },

    # === LLM CHAT COMPLETION ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "create_chat_completion",
        "module": "llm",
        "description": "Creates chat completions using various language models. Supports conversation context and tool calling capabilities.",
        "proxy_ids": ["llm", "chat", "completion"],
        "parameters": {
            "type": "object",
            "properties": {
                "messages": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "role": {"type": "string"},
                            "content": {"type": "string"}
                        }
                    },
                    "description": "List of messages in the conversation"
                },
                "model": {"type": "string", "description": "The model to use for completion"},
                "temperature": {"type": "number", "description": "Sampling temperature"},
                "max_tokens": {"type": "integer", "description": "Maximum tokens to generate"}
            },
            "required": ["messages"]
        },
        "example": {
            "tool_name": "create_chat_completion",
            "params": {
                "messages": [{"role": "user", "content": "Hello!"}],
                "model": "gpt-4"
            }
        }
    },

    # === TERMINATE PROCESS ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "terminate",
        "module": "control",
        "description": "Terminate or stop processes, operations, or ongoing tasks. Useful for cleanup and process management.",
        "proxy_ids": ["control", "terminate", "cleanup"],
        "parameters": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "What to terminate (process, operation, session)"
                },
                "reason": {
                    "type": "string",
                    "description": "Reason for termination"
                },
                "force": {
                    "type": "boolean",
                    "description": "Force termination if graceful shutdown fails",
                    "default": False
                }
            },
            "required": ["target"]
        },
        "example": {
            "tool_name": "terminate",
            "params": {
                "target": "web_server",
                "reason": "Maintenance"
            }
        }
    },

    # === HUMAN INTERACTION ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "ask_human",
        "module": "human",
        "description": "Use this tool to ask human for help.",
        "proxy_ids": ["human", "interaction", "input"],
        "parameters": {
            "type": "object",
            "properties": {
                "inquire": {
                    "type": "string",
                    "description": "The question you want to ask human."
                }
            },
            "required": ["inquire"]
        },
        "example": {
            "tool_name": "ask_human",
            "params": {
                "inquire": "Should I proceed with deploying this code?"
            }
        }
    },

    # === DATA VISUALIZATION TOOL ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "data_visualization",
        "module": "visualization",
        "description": "Visualize statistical chart or Add insights in chart with JSON info from visualization_preparation tool. Can generate charts (png/html) and optional chart insights (.md).",
        "proxy_ids": ["visualization", "chart", "data"],
        "parameters": {
            "type": "object",
            "properties": {
                "json_path": {
                    "type": "string",
                    "description": "file path of json info with '.json' in the end"
                },
                "output_type": {
                    "type": "string",
                    "enum": ["png", "html"],
                    "description": "Rendering format (html=interactive)",
                    "default": "html"
                },
                "tool_type": {
                    "type": "string",
                    "enum": ["visualization", "insight"],
                    "description": "visualize chart or add insights",
                    "default": "visualization"
                },
                "language": {
                    "type": "string",
                    "enum": ["zh", "en"],
                    "description": "english(en) / chinese(zh)",
                    "default": "en"
                }
            },
            "required": ["json_path"]
        },
        "example": {
            "tool_name": "data_visualization",
            "params": {
                "json_path": "/workspace/visualization.json",
                "output_type": "html",
                "tool_type": "visualization"
            }
        }
    },

    # === EXPORT PROJECT ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "export_project",
        "module": "project",
        "description": "Zips the current project workspace and prepares it for download. Use this ONLY after the project is built and tested successfully. This is the FINAL step - call this to deliver the completed project to the user.",
        "proxy_ids": ["export", "project", "download", "zip"],
        "parameters": {
            "type": "object",
            "properties": {
                "source_path": {
                    "type": "string",
                    "description": "The directory path to zip (e.g., /workspace/session_123/my-app)",
                },
                "output_filename": {
                    "type": "string",
                    "description": "Desired name for the zip file (e.g., task-manager-v1)",
                }
            },
            "required": ["source_path"],
        },
        "example": {
            "tool_name": "export_project",
            "params": {
                "source_path": "/workspace/my-app",
                "output_filename": "my-app-v1"
            }
        }
    },

    # === YOUTUBE TRANSCRIPT ===
    {
        "uuid": str(uuid.uuid4()),
        "name": "youtube_transcript",
        "module": "media",
        "description": "Extract transcripts from YouTube videos. Can extract from current browser page, specific URL, or video ID. Returns full transcript with timestamps.",
        "proxy_ids": ["youtube", "transcript", "video", "subtitles"],
        "parameters": {
            "type": "object",
            "properties": {
                "youtube_url": {
                    "type": "string",
                    "description": "(Optional) Full YouTube URL. If not provided, will extract from current browser page.",
                },
                "video_id": {
                    "type": "string",
                    "description": "(Optional) YouTube video ID. If not provided, will extract from URL or browser.",
                },
                "language": {
                    "type": "string",
                    "description": "(Optional) Preferred transcript language code (default: 'en')",
                    "default": "en",
                },
                "format": {
                    "type": "string",
                    "enum": ["full", "summary", "timestamps"],
                    "description": "(Optional) Output format: 'full', 'summary', 'timestamps'. Default: 'summary'",
                    "default": "summary",
                },
            },
            "required": [],
        },
        "example": {
            "tool_name": "youtube_transcript",
            "params": {
                "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "format": "summary"
            }
        }
    }
]



def _clone(entry: ToolEntry) -> ToolEntry:
    """Return a deep copy so callers cannot mutate the catalogue."""
    return deepcopy(entry)


def get_all_tools() -> List[ToolEntry]:
    """Return every tool definition."""
    return [_clone(tool) for tool in _TOOL_CATALOG]


def get_tool_by_uuid(tool_uuid: str) -> Optional[ToolEntry]:
    """Return a single tool definition by uuid."""
    for tool in _TOOL_CATALOG:
        if tool["uuid"] == tool_uuid:
            return _clone(tool)
    return None


def get_tool_by_id(tool_id: str) -> Optional[ToolEntry]:
    """Return a single tool definition by name or module."""
    # Try by name first
    for tool in _TOOL_CATALOG:
        if tool["name"] == tool_id:
            return _clone(tool)
    
    # Try by module if name not found
    for tool in _TOOL_CATALOG:
        if tool["module"] == tool_id:
            return _clone(tool)
    
    return None


def get_tools_for_proxy(proxy_id: str) -> List[ToolEntry]:
    """Return all tools registered to a specific proxy identifier."""
    matched: List[ToolEntry] = []
    for tool in _TOOL_CATALOG:
        proxy_ids = tool.get("proxy_ids", [])
        if proxy_id in proxy_ids:
            matched.append(_clone(tool))
    return matched


def get_tool_by_name(tool_name: str) -> Optional[ToolEntry]:
    """Return a single tool definition by name."""
    for tool in _TOOL_CATALOG:
        if tool["name"] == tool_name:
            return _clone(tool)
    return None


def get_tools_by_module(module: str) -> List[ToolEntry]:
    """Return all tools for a specific module."""
    matched: List[ToolEntry] = []
    for tool in _TOOL_CATALOG:
        if tool["module"] == module:
            matched.append(_clone(tool))
    return matched


def search_tools_by_description(query: str, limit: int = 10) -> List[ToolEntry]:
    """
    Search tools by description using Qdrant semantic search if available,
    falling back to simple text search.
    """
    # Try Qdrant semantic search first
    try:
        from app.memory.tool_indexer import search_tools_in_qdrant
        qdrant_results = search_tools_in_qdrant(query, limit)
        if qdrant_results:
            return [_clone(t) for t in qdrant_results]
    except Exception as e:
        # Log error but continue to fallback
        # We don't have logger here, but could print or ignore
        pass

    # Fallback to basic text search
    query_lower = query.lower()
    results = []
    
    for tool in _TOOL_CATALOG:
        # Search in description, name, and module
        searchable_text = f"{tool['description']} {tool['name']} {tool['module']}".lower()
        if query_lower in searchable_text:
            results.append(_clone(tool))
    
    return results[:limit]


# === BROWSER-USE TOOLS INTEGRATION ===

def get_browser_use_tools() -> List[ToolEntry]:
    """Get all browser-use tools in ToolEntry format"""
    browser_tools = [
        # === NAVIGATION TOOLS ===
        {
            "uuid": str(uuid.uuid4()),
            "name": "go_to_url",
            "module": "browser",
            "description": "Navigate to any URL. Essential for web browsing, research, and accessing web resources. Supports any valid web address including HTTP, HTTPS, and local development servers.",
            "proxy_ids": ["browser", "navigation", "web_browsing"],
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL to navigate to. Must be a valid web address starting with http://, https://, or file://"
                    }
                },
                "required": ["url"]
            },
            "example": {
                "tool_name": "go_to_url",
                "params": {"url": "https://example.com"}
            }
        },
        
        {
            "uuid": str(uuid.uuid4()),
            "name": "go_back",
            "module": "browser",
            "description": "Navigate back in browser history. Allows retracing steps during research or browsing workflows.",
            "proxy_ids": ["browser", "navigation", "history"],
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            },
            "example": {
                "tool_name": "go_back",
                "params": {}
            }
        },
        
        {
            "uuid": str(uuid.uuid4()),
            "name": "open_tab",
            "module": "browser",
            "description": "Open new browser tab with URL. Enables multi-tab workflows and parallel research tasks.",
            "proxy_ids": ["browser", "tabs", "multi_tasking"],
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "URL to open in new tab"
                    }
                },
                "required": ["url"]
            },
            "example": {
                "tool_name": "open_tab",
                "params": {"url": "https://github.com"}
            }
        },
        
        {
            "uuid": str(uuid.uuid4()),
            "name": "close_tab",
            "module": "browser",
            "description": "Close current browser tab. Clean up tab management and memory usage.",
            "proxy_ids": ["browser", "tabs", "cleanup"],
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            },
            "example": {
                "tool_name": "close_tab",
                "params": {}
            }
        },
        
        {
            "uuid": str(uuid.uuid4()),
            "name": "switch_tab",
            "module": "browser",
            "description": "Switch to different browser tab by ID. Manage multiple open tabs and workflows.",
            "proxy_ids": ["browser", "tabs", "workflow"],
            "parameters": {
                "type": "object",
                "properties": {
                    "tab_id": {
                        "type": "integer",
                        "description": "ID of the tab to switch to (0-based index)"
                    }
                },
                "required": ["tab_id"]
            },
            "example": {
                "tool_name": "switch_tab",
                "params": {"tab_id": 2}
            }
        },

        # === INTERACTION TOOLS ===
        {
            "uuid": str(uuid.uuid4()),
            "name": "click_element",
            "module": "browser",
            "description": "Click element by index number from browser state. Fundamental interaction for button clicks, links, and form submission.",
            "proxy_ids": ["browser", "interaction", "clicking"],
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {
                        "type": "integer",
                        "description": "Element index number from current browser state (0-based)"
                    }
                },
                "required": ["index"]
            },
            "example": {
                "tool_name": "click_element",
                "params": {"index": 5}
            }
        },
        
        {
            "uuid": str(uuid.uuid4()),
            "name": "input_text",
            "module": "browser",
            "description": "Fill input fields by index. Essential for form automation, search queries, and data entry.",
            "proxy_ids": ["browser", "input", "forms"],
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {
                        "type": "integer",
                        "description": "Input field index from browser state"
                    },
                    "text": {
                        "type": "string",
                        "description": "Text to input into the field"
                    }
                },
                "required": ["index", "text"]
            },
            "example": {
                "tool_name": "input_text",
                "params": {"index": 3, "text": "search query"}
            }
        },

        # === SCROLLING TOOLS ===
        {
            "uuid": str(uuid.uuid4()),
            "name": "scroll_down",
            "module": "browser",
            "description": "Scroll down by specified pixels. Navigate through long pages and content.",
            "proxy_ids": ["browser", "scrolling", "navigation"],
            "parameters": {
                "type": "object",
                "properties": {
                    "scroll_amount": {
                        "type": "integer",
                        "description": "Pixels to scroll down (positive number)"
                    }
                },
                "required": ["scroll_amount"]
            },
            "example": {
                "tool_name": "scroll_down",
                "params": {"scroll_amount": 500}
            }
        },
        
        {
            "uuid": str(uuid.uuid4()),
            "name": "scroll_up",
            "module": "browser",
            "description": "Scroll up by specified pixels. Navigate back through page content.",
            "proxy_ids": ["browser", "scrolling", "navigation"],
            "parameters": {
                "type": "object",
                "properties": {
                    "scroll_amount": {
                        "type": "integer",
                        "description": "Pixels to scroll up (positive number)"
                    }
                },
                "required": ["scroll_amount"]
            },
            "example": {
                "tool_name": "scroll_up",
                "params": {"scroll_amount": 500}
            }
        },
        
        {
            "uuid": str(uuid.uuid4()),
            "name": "scroll_to_text",
            "module": "browser",
            "description": "Scroll until specific text is visible. Navigate to specific content on pages.",
            "proxy_ids": ["browser", "scrolling", "content_finding"],
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "Text to search for and scroll to"
                    }
                },
                "required": ["text"]
            },
            "example": {
                "tool_name": "scroll_to_text",
                "params": {"text": "Contact Us"}
            }
        },

        # === KEYBOARD TOOLS ===
        {
            "uuid": str(uuid.uuid4()),
            "name": "send_keys",
            "module": "browser",
            "description": "Send keyboard shortcuts and key combinations. Handle keyboard navigation, shortcuts, and special keys.",
            "proxy_ids": ["browser", "keyboard", "shortcuts"],
            "parameters": {
                "type": "object",
                "properties": {
                    "keys": {
                        "type": "string",
                        "description": "Key combination (e.g., 'Ctrl+A', 'Escape', 'F5')"
                    }
                },
                "required": ["keys"]
            },
            "example": {
                "tool_name": "send_keys",
                "params": {"keys": "Ctrl+A"}
            }
        },

        # === FORM TOOLS ===
        {
            "uuid": str(uuid.uuid4()),
            "name": "get_dropdown_options",
            "module": "browser",
            "description": "Get available options from dropdown menu by index. Inspect form options before selection.",
            "proxy_ids": ["browser", "forms", "dropdowns"],
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {
                        "type": "integer",
                        "description": "Dropdown element index from browser state"
                    }
                },
                "required": ["index"]
            },
            "example": {
                "tool_name": "get_dropdown_options",
                "params": {"index": 7}
            }
        },
        
        {
            "uuid": str(uuid.uuid4()),
            "name": "select_dropdown_option",
            "module": "browser",
            "description": "Select specific option from dropdown menu. Automate form selections and choices.",
            "proxy_ids": ["browser", "forms", "selection"],
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {
                        "type": "integer",
                        "description": "Dropdown element index"
                    },
                    "text": {
                        "type": "string",
                        "description": "Option text to select"
                    }
                },
                "required": ["index", "text"]
            },
            "example": {
                "tool_name": "select_dropdown_option",
                "params": {"index": 7, "text": "United States"}
            }
        },

        # === SEARCH TOOLS ===
        {
            "uuid": str(uuid.uuid4()),
            "name": "web_search",
            "module": "browser",
            "description": "Google search and auto-navigate to first result. Quick information retrieval and research.",
            "proxy_ids": ["browser", "search", "research"],
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query for Google search"
                    }
                },
                "required": ["query"]
            },
            "example": {
                "tool_name": "web_search",
                "params": {"query": "Python frameworks"}
            }
        },

        # === TIMING TOOLS ===
        {
            "uuid": str(uuid.uuid4()),
            "name": "wait",
            "module": "browser",
            "description": "Wait for specified seconds. Handle page loading delays and timing issues.",
            "proxy_ids": ["browser", "timing", "delays"],
            "parameters": {
                "type": "object",
                "properties": {
                    "seconds": {
                        "type": "integer",
                        "description": "Seconds to wait"
                    }
                },
                "required": ["seconds"]
            },
            "example": {
                "tool_name": "wait",
                "params": {"seconds": 5}
            }
        },

        # === CONTENT TOOLS ===
        {
            "uuid": str(uuid.uuid4()),
            "name": "extract_content",
            "module": "browser",
            "description": "AI-powered content extraction with LLM. Get structured information from web pages using natural language goals.",
            "proxy_ids": ["browser", "extraction", "ai_analysis"],
            "parameters": {
                "type": "object",
                "properties": {
                    "goal": {
                        "type": "string",
                        "description": "Natural language description of what to extract from the page"
                    }
                },
                "required": ["goal"]
            },
            "example": {
                "tool_name": "extract_content",
                "params": {"goal": "Get product prices"}
            }
        },

        # === THE SUPER-TOOL: EXECUTE_JS ===
        {
            "uuid": str(uuid.uuid4()),
            "name": "execute_js",
            "module": "browser-advanced",
            "description": "Execute ANY JavaScript - unlocks 700+ Playwright capabilities. Use for advanced browser automation not covered by other tools. Access full Playwright API including: page.screenshot(), page.pdf(), network interception, cookie management, file uploads, mouse/keyboard actions, locator methods, element visibility checks, storage access, and custom JavaScript execution. Perfect for complex web automation, data extraction, and browser control beyond high-level actions.",
            "proxy_ids": ["browser", "javascript", "advanced_automation", "playwright_api"],
            "parameters": {
                "type": "object",
                "properties": {
                    "js_code": {
                        "type": "string",
                        "description": "JavaScript code to execute. Can return values, manipulate DOM, access browser APIs, or perform complex operations. Examples: document.title, Array.from(document.querySelectorAll('a')).map(a => ({href: a.href, text: a.textContent})), page.screenshot(), window.innerWidth"
                    }
                },
                "required": ["js_code"]
            },
            "example": {
                "tool_name": "execute_js",
                "params": {"js_code": "return document.title;"},
                "usage_examples": [
                    "document.querySelectorAll('a').length",
                    "return page.screenshot({fullPage: true})",
                    "JSON.stringify(Array.from(document.querySelectorAll('form')).map(f => ({action: f.action, method: f.method})))",
                    "window.scrollTo(0, document.body.scrollHeight)",
                    "document.querySelector('#submit-button').click()"
                ]
            }
        }
    ]
    
    return [_clone(tool) for tool in browser_tools]


def get_all_tools() -> List[ToolEntry]:
    """Return every tool definition."""
    all_tools = []
    all_tools.extend(_TOOL_CATALOG)  # Your existing tools
    all_tools.extend(get_browser_use_tools())  # Browser-use tools
    all_tools.extend(get_youtube_tools())  # YouTube transcript tools
    all_tools.extend(get_export_tools())  # Project export tools
    return [_clone(tool) for tool in all_tools]


def find_browser_tools_for_query(query: str) -> List[ToolEntry]:
    """Find browser tools using semantic search (placeholder implementation)"""
    all_tools = get_all_tools()
    browser_tools = [tool for tool in all_tools if tool.get("module", "").startswith("browser")]
    
    # Simple text search (replace with Qdrant semantic search)
    results = []
    query_lower = query.lower()
    for tool in browser_tools:
        searchable_text = f"{tool['description']} {tool['name']} {' '.join(tool.get('proxy_ids', []))}"
        if query_lower in searchable_text.lower():
            results.append(tool)
    
    return results[:5]  # Return top 5 matches


def get_youtube_tools() -> List[ToolEntry]:
    youtube_tools = [
        {
            "uuid": str(uuid.uuid4()),
            "name": "youtube_transcript",
            "module": "youtube",
            "description": "Extract transcripts from YouTube videos. Can use the current browser page, a specific YouTube URL, or a direct video ID, and returns full, summary, or timestamped transcript text for analysis.",
            "proxy_ids": ["youtube", "video", "transcript", "research"],
            "parameters": {
                "type": "object",
                "properties": {
                    "youtube_url": {
                        "type": "string",
                        "description": "(Optional) Full YouTube URL, e.g. https://www.youtube.com/watch?v=dQw4w9WgXcQ. If not provided, the current browser page URL may be used."
                    },
                    "video_id": {
                        "type": "string",
                        "description": "(Optional) YouTube video ID (e.g. dQw4w9WgXcQ). Used if URL or browser context is not available."
                    },
                    "language": {
                        "type": "string",
                        "description": "(Optional) Preferred transcript language code.",
                        "default": "en"
                    },
                    "format": {
                        "type": "string",
                        "enum": ["full", "summary", "timestamps"],
                        "description": "(Optional) Output format: 'full' (all text), 'summary' (first segments), or 'timestamps' (with timing).",
                        "default": "summary"
                    }
                },
                "required": [],
            },
            "example": {
                "tool_name": "youtube_transcript",
                "params": {
                    "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                    "format": "summary"
                }
            }
        }
    ]
    return [_clone(tool) for tool in youtube_tools]


def get_export_tools() -> List[ToolEntry]:
    export_tools = [
        {
            "uuid": str(uuid.uuid4()),
            "name": "export_project",
            "module": "export",
            "description": "Zip a completed project workspace and prepare it for download. Intended as the final delivery step once the build is complete and tested.",
            "proxy_ids": ["export", "archive", "delivery", "project"],
            "parameters": {
                "type": "object",
                "properties": {
                    "source_path": {
                        "type": "string",
                        "description": "Directory path to zip (e.g., /workspace/session_123/my-app). Must exist and be a directory.",
                    },
                    "output_filename": {
                        "type": "string",
                        "description": "Desired base name for the zip file (without .zip extension).",
                    },
                },
                "required": ["source_path"],
            },
            "example": {
                "tool_name": "export_project",
                "params": {
                    "source_path": "/workspace/session_123/my-app",
                    "output_filename": "my-app-v1",
                },
            },
        }
    ]
    return [_clone(tool) for tool in export_tools]
