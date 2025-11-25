"""
Export Project Tool - Zips completed projects for download
"""
import shutil
import os
import uuid
from typing import Any
from pathlib import Path
from app.tool.base import BaseTool, ToolResult
from app.logger import logger


class ExportProjectTool(BaseTool):
    """
    Zips a project workspace and prepares it for download.
    Use this ONLY after the project is built and tested successfully.
    """
    
    name: str = "export_project"
    description: str = (
        "Zips the current project workspace and prepares it for download. "
        "Use this ONLY after the project is built and tested successfully. "
        "This is the FINAL step - call this to deliver the completed project to the user."
    )
    parameters: dict = {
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
    }

    async def execute(self, source_path: str, output_filename: str = "project_export") -> ToolResult:
        """
        Zips the project and creates a download link.
        
        Args:
            source_path: Directory to zip
            output_filename: Name for the zip file (without .zip extension)
            
        Returns:
            ToolResult with download URL or error
        """
        try:
            # Validate source path exists
            if not os.path.exists(source_path):
                return ToolResult(error=f"Source path does not exist: {source_path}")
            
            if not os.path.isdir(source_path):
                return ToolResult(error=f"Source path is not a directory: {source_path}")
            
            # Create exports directory if it doesn't exist
            export_dir = Path("exports")
            export_dir.mkdir(exist_ok=True)
            
            # Generate unique zip filename
            zip_name = f"{output_filename}_{uuid.uuid4().hex[:8]}"
            zip_path = export_dir / zip_name
            
            logger.info(f"📦 Zipping project from {source_path} to {zip_path}.zip")
            
            # Create the zip archive
            shutil.make_archive(str(zip_path), 'zip', source_path)
            
            # Construct the download URL
            download_url = f"http://localhost:8002/exports/{zip_name}.zip"
            
            logger.info(f"✅ Project exported successfully: {download_url}")
            
            return ToolResult(
                output=f"✅ Project zipped successfully!\n\n"
                       f"📥 Download URL: {download_url}\n"
                       f"📦 File: {zip_name}.zip\n"
                       f"📂 Source: {source_path}"
            )

        except Exception as e:
            logger.error(f"❌ Export failed: {e}")
            return ToolResult(error=f"Failed to zip project: {str(e)}")
