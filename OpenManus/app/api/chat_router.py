"""
Chat Router - Lists all programs and their capabilities
"""
from fastapi import APIRouter
from typing import Dict, Any

router = APIRouter()

@router.get("/api/chat")
async def list_programs():
    """
    Lists all available programs and what they do
    """
    return {
        "programs": [
            {
                "name": "web_chromedev_tools",
                "description": "Chrome DevTools Protocol (CDP) - 27 low-level browser tools",
                "endpoint": "/api/web_chromedev_tools",
                "use_case": "Fine-grained browser control, network inspection, performance monitoring"
            },
            {
                "name": "browser-use",
                "description": "High-level browser automation tool for research and web interaction",
                "endpoint": "/api/browser-use",
                "use_case": "Navigate websites, extract data, fill forms, research automation"
            },
            {
                "name": "terminal",
                "description": "Terminal command execution and file system operations",
                "endpoint": "/api/terminal",
                "use_case": "Execute commands, create/delete files, manage folders, curl APIs"
            },
            {
                "name": "code",
                "description": "Code editor for development after documentation/PRD phase",
                "endpoint": "/api/code",
                "use_case": "Write, edit, and manage code files"
            },
            {
                "name": "sequential_thinking",
                "description": "Dynamic reasoning over complex multi-step tasks",
                "endpoint": "/api/sequential_thinking",
                "use_case": "Complex planning, error prevention, context management"
            }
        ],
        "system_prompt_endpoint": "/api/system_prompt",
        "workflow": "Start with /api/system_prompt, then explore programs as needed"
    }
