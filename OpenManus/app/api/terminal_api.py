"""Terminal API - exposes lightweight metadata about the shared shell tool."""
from fastapi import APIRouter, HTTPException

from app.memory.tool_catalog import get_tool_by_id

router = APIRouter()


@router.get("/api/terminal")
async def list_terminal_tool():
    """Return simplified metadata for the terminal tool."""
    tool = get_tool_by_id("terminal")
    if not tool:
        raise HTTPException(status_code=404, detail="Terminal tool not registered")

    system_prompt = (
        "You are operating inside a Debian-based terminal whose output is mirrored to the user. "
        "Follow the PRD/ARD workflow thedoc expects: verify scaffolded folders (docs/, specs/, src/, tests/, scripts/), "
        "and append updates to README.md, PRD.md, and ARD.md rather than recreating them. Document every command with rationale, "
        "install required dependencies (apt, pip, npm, etc.) while capturing versions, research in the browser when unsure, and keep "
        "docs/tests synchronized with executed work."
    )

    quick_reference = tool.get("quick_reference", [])
    terminal_commands = tool.get("terminal_commands", [])

    enriched_tool = {
        **tool,
        "system_prompt": system_prompt,
        "quick_reference": quick_reference,
        "terminal_commands": terminal_commands,
    }

    return enriched_tool