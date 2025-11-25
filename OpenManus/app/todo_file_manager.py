"""
Todo File Manager - Coordinates todo.md creation and updates across the Manus system.

This module provides centralized management of todo files for the Manus-style autonomous loop,
ensuring consistent file operations and real-time UI coordination.
"""

import re
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime

from app.logger import logger
from app.tool.str_replace_editor import StrReplaceEditor


class TodoFileManager:
    """Manages todo file creation, updates, and coordination across the Manus system."""
    
    def __init__(self):
        self.editor = StrReplaceEditor()

        # Determine where to persist Manus session artifacts.
        # Prefer MANUS_SESSION_PATH, fall back to /workspace, then to ~/manus_sessions.
        default_session_path = Path(os.getenv("MANUS_SESSION_PATH", "/workspace/manus_sessions"))
        fallback_session_path = Path.home() / "manus_sessions"

        self.base_session_path = default_session_path

        try:
            self.base_session_path.mkdir(parents=True, exist_ok=True)
        except PermissionError:
            logger.warning(
                "Unable to create session directory at %s due to permission error. Falling back to %s",
                self.base_session_path,
                fallback_session_path,
            )
            self.base_session_path = fallback_session_path
            self.base_session_path.mkdir(parents=True, exist_ok=True)

        self.status_markers = {
            "PENDING": "[ ]",
            "IN_PROGRESS": "[-]",
            "COMPLETED": "[x]",
            "FAILED": "[!]",
        }

    async def ensure_todo(self, session_id: str, plan_id: str, initial_steps: List[Dict]) -> str:
        """
        Ensure todo file exists and is initialized with plan steps.
        
        Args:
            session_id: Unique session identifier
            plan_id: Plan identifier for tracking
            initial_steps: List of step dictionaries from sequential thinking
            
        Returns:
            Absolute path to the todo file
        """
        # Create session directory
        session_dir = self.base_session_path / session_id
        session_dir.mkdir(parents=True, exist_ok=True)
        
        todo_path = session_dir / "todo.md"

        # Create or update todo file with initial steps
        todo_content = self._generate_todo_content(initial_steps, session_id, plan_id)

        if await self._file_exists(str(todo_path)):
            # Update existing file with the new plan content
            view_result = await self.editor.execute(
                command="view",
                path=str(todo_path)
            )
            current_content = str(view_result)
            await self.editor.execute(
                command="str_replace",
                path=str(todo_path),
                old_str=current_content,
                new_str=todo_content
            )
        else:
            # Create new file
            await self.editor.execute(
                command="create",
                path=str(todo_path),
                file_text=todo_content
            )

        logger.info(f"📝 Todo file ensured at: {todo_path}")
        return str(todo_path)
    
    async def write_status_update(self, todo_path: str, step_id: str, status: str, notes: str = "") -> bool:
        """
        Update a specific step's status in the todo file.
        
        Args:
            todo_path: Path to todo file
            step_id: Step identifier to update
            status: New status (TODO, IN_PROGRESS, COMPLETED, FAILED)
            notes: Optional notes about the update
            
        Returns:
            Success status
        """
        try:
            status_key = status.upper()
            marker = self.status_markers.get(status_key)
            if not marker:
                logger.warning(
                    "Unknown status '%s' supplied for step %s. Falling back to PENDING.",
                    status,
                    step_id,
                )
                status_key = "PENDING"
                marker = self.status_markers[status_key]

            # Read current content to find the step
            view_result = await self.editor.execute(
                command="view",
                path=todo_path
            )

            current_content = str(view_result)
            lines = current_content.split('\n')

            step_pattern = re.compile(rf"^(.*?)(\[.?\]\s+)?(\[{re.escape(step_id)}\].*)$")

            for idx, line in enumerate(lines):
                match = step_pattern.match(line)
                if not match:
                    continue

                prefix, _old_marker, suffix = match.groups()
                new_line = f"{prefix}{marker} {suffix}"
                lines[idx] = new_line

                if notes:
                    # Add notes as a sub-bullet immediately after the line
                    note_line = f"    - {notes}"
                    lines.insert(idx + 1, note_line)

                break

            new_content = '\n'.join(lines)

            if new_content == current_content:
                logger.warning(
                    "No matching step '%s' found in todo file %s. Skipping status update.",
                    step_id,
                    todo_path,
                )
                return False

            # Write updated content
            await self.editor.execute(
                command="str_replace",
                path=todo_path,
                old_str=current_content,
                new_str=new_content
            )

            logger.info(f"✅ Updated step {step_id} to {status_key} in {todo_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to update todo status: {e}")
            return False
    
    async def append_execution_result(self, todo_path: str, step_id: str, result: Dict) -> bool:
        """
        Append execution results to the todo file.
        
        Args:
            todo_path: Path to todo file
            step_id: Step identifier
            result: Execution result dictionary
            
        Returns:
            Success status
        """
        try:
            notes = f"Execution completed at {datetime.now().isoformat()}"
            if result.get('success'):
                notes += f" - Success: {result.get('output', 'Completed')[:100]}..."
            else:
                notes += f" - Failed: {result.get('error', 'Unknown error')}"
            
            return await self.write_status_update(todo_path, step_id, "COMPLETED", notes)
            
        except Exception as e:
            logger.error(f"Failed to append execution result: {e}")
            return False
    
    async def add_validation_section(self, todo_path: str, validation_results: List[Dict]) -> bool:
        """
        Add validation section to todo file during Observe phase.
        
        Args:
            todo_path: Path to todo file
            validation_results: List of validation results
            
        Returns:
            Success status
        """
        try:
            validation_content = "\n\n## 📊 Validation Results\n\n"
            
            for i, result in enumerate(validation_results, 1):
                status_emoji = "✅" if result.get('valid', False) else "❌"
                validation_content += f"{i}. {status_emoji} {result.get('check', 'Unknown check')}\n"
                if result.get('details'):
                    validation_content += f"   - {result.get('details')}\n"
            
            validation_content += f"\n*Validated at: {datetime.now().isoformat()}*\n"
            
            # Append to end of file
            view_result = await self.editor.execute(
                command="view",
                path=todo_path
            )
            
            current_content = str(view_result)
            new_content = current_content + validation_content
            
            await self.editor.execute(
                command="str_replace",
                path=todo_path,
                old_str=current_content,
                new_str=new_content
            )
            
            logger.info(f"✅ Added validation section to {todo_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add validation section: {e}")
            return False
    
    async def add_learning_notes(self, todo_path: str, learning_notes: List[str]) -> bool:
        """
        Add learning notes during Update phase.
        
        Args:
            todo_path: Path to todo file
            learning_notes: List of learning insights
            
        Returns:
            Success status
        """
        try:
            learning_content = "\n\n## 🧠 Learning Insights\n\n"
            
            for i, note in enumerate(learning_notes, 1):
                learning_content += f"{i}. {note}\n"
            
            learning_content += f"\n*Updated at: {datetime.now().isoformat()}*\n"
            
            # Append to end of file
            view_result = await self.editor.execute(
                command="view",
                path=todo_path
            )
            
            current_content = str(view_result)
            new_content = current_content + learning_content
            
            await self.editor.execute(
                command="str_replace",
                path=todo_path,
                old_str=current_content,
                new_str=new_content
            )
            
            logger.info(f"✅ Added learning notes to {todo_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add learning notes: {e}")
            return False
    
    def _generate_todo_content(self, steps: List[Dict], session_id: str, plan_id: str) -> str:
        """Generate initial todo markdown content from plan steps."""
        content = f"""# 🎯 Manus Todo - Session {session_id}

**Plan ID**: {plan_id}
**Created**: {datetime.now().isoformat()}
**Status**: 🟡 Planning Phase

## 📋 Execution Steps

"""
        
        default_marker = self.status_markers["PENDING"]

        for i, step in enumerate(steps, 1):
            step_id = step.get('id', f'step_{i}')
            description = step.get('description', 'Unknown step')
            agent_tag = step.get('agent_tag', '')

            if agent_tag:
                content += f"{i}. [{agent_tag}] {default_marker} [{step_id}] {description}\n"
            else:
                content += f"{i}. {default_marker} [{step_id}] {description}\n"
        
        content += f"""

---

*This todo file is automatically managed by the Manus autonomous system.*
*Updates will be streamed in real-time as execution progresses.*
"""
        
        return content
    
    async def _file_exists(self, path: str) -> bool:
        """Check if a file exists using the editor tool."""
        try:
            await self.editor.execute(command="view", path=path)
            return True
        except Exception:
            return False
    
    async def get_todo_status(self, todo_path: str) -> Dict[str, Any]:
        """
        Get current status of todo file for API responses.
        
        Args:
            todo_path: Path to todo file
            
        Returns:
            Status dictionary with counts and metadata
        """
        try:
            view_result = await self.editor.execute(
                command="view",
                path=todo_path
            )
            
            content = str(view_result)
            
            # Count statuses
            total_steps = content.count("[ ]") + content.count("[x]") + content.count("[-]")
            completed_steps = content.count("[x]")
            in_progress_steps = content.count("[-]")
            pending_steps = content.count("[ ]")
            
            return {
                "todo_path": todo_path,
                "exists": True,
                "total_steps": total_steps,
                "completed_steps": completed_steps,
                "in_progress_steps": in_progress_steps,
                "pending_steps": pending_steps,
                "completion_percentage": (completed_steps / total_steps * 100) if total_steps > 0 else 0,
                "last_updated": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get todo status: {e}")
            return {
                "todo_path": todo_path,
                "exists": False,
                "error": str(e)
            }


# Global instance
todo_manager = TodoFileManager()


# Convenience functions for easy integration
async def ensure_todo_file(session_id: str, plan_id: str, steps: List[Dict]) -> str:
    """Convenience function to ensure todo file exists."""
    return await todo_manager.ensure_todo(session_id, plan_id, steps)

async def update_todo_status(todo_path: str, step_id: str, status: str, notes: str = "") -> bool:
    """Convenience function to update todo status."""
    return await todo_manager.write_status_update(todo_path, step_id, status, notes)

async def get_todo_file_status(todo_path: str) -> Dict[str, Any]:
    """Convenience function to get todo status."""
    return await todo_manager.get_todo_status(todo_path)