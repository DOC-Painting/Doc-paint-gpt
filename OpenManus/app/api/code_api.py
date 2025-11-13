"""
Code API - Editor for development phase
"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/api/code")
async def list_code_operations():
    """
    Lists code editor operations for development phase
    """
    return {
        "name": "Code Editor API",
        "description": "Development editor for writing and managing code after documentation/PRD phase",
        "phase": "Development (after documentation and PRD complete)",
        "endpoints": {
            "create_file": {
                "method": "POST",
                "url": "/api/code/create",
                "curl_command": "curl -X POST http://localhost:8002/api/code/create -H 'Content-Type: application/json' -d '{\"path\": \"/workspace/src/main.py\", \"content\": \"def hello():\\n    print(\\\"Hello World\\\")\", \"language\": \"python\"}'",
                "payload": {
                    "path": "string (required)",
                    "content": "string (required)",
                    "language": "string (optional)"
                },
                "example": {
                    "path": "/workspace/src/main.py",
                    "content": "def hello():\n    print('Hello World')",
                    "language": "python"
                }
            },
            "edit_file": {
                "method": "POST",
                "url": "/api/code/edit",
                "payload": {
                    "path": "string (required)",
                    "changes": "array (required)",
                    "operation": "replace|insert|delete"
                }
            },
            "read_file": {
                "method": "GET",
                "url": "/api/code/read",
                "params": {"path": "string (required)"}
            },
            "delete_file": {
                "method": "DELETE",
                "url": "/api/code/delete",
                "params": {"path": "string (required)"}
            },
            "list_files": {
                "method": "GET",
                "url": "/api/code/list",
                "params": {"directory": "string (optional, default: /workspace)"}
            }
        },
        "supported_languages": [
            "python", "javascript", "typescript", "html", "css", "json",
            "yaml", "markdown", "bash", "sql", "dockerfile", "go", "rust",
            "java", "cpp", "c", "php", "ruby", "swift", "kotlin"
        ],
        "features": {
            "syntax_highlighting": true,
            "auto_completion": true,
            "error_detection": true,
            "formatting": true,
            "git_integration": true,
            "multi_file": true
        },
        "workflow": {
            "1_documentation": "Create documentation and PRD first",
            "2_planning": "Use sequential thinking to plan architecture",
            "3_development": "Use code API to implement solution",
            "4_testing": "Run tests in terminal",
            "5_deployment": "Deploy via terminal commands"
        },
        "integration": {
            "terminal": "Use /api/terminal for running code",
            "browser": "Use /api/browser-use for web development testing",
            "memory": "Use /api/memory to store development insights",
            "filesystem": "Integrated with /workspace directory"
        }
    }
