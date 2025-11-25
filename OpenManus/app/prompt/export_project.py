"""
Export Project Tool - Usage Guide
Prompts and instructions for using the export_project tool
"""

EXPORT_PROJECT_TOOL_USAGE = """
## Export Project Tool - Usage Guide

The `export_project` tool is the **FINAL** step in your workflow. It packages the entire project workspace into a downloadable ZIP file for the user.

### When to Use
✅ **USE export_project when:**
- You have completed the user's request.
- You have **verified** that the code works (tests passed, app runs).
- You have created all necessary files (requirements.txt, README.md, source code).
- You are ready to hand off the work to the user.

❌ **DO NOT use export_project when:**
- The project is still incomplete.
- You haven't tested the code yet.
- You are just saving intermediate work (the workspace is already persistent).

### Usage
```json
{
  "source_path": "/workspace/project_name",
  "output_filename": "project_name_v1"
}
```

### Parameters
- `source_path` (required): The absolute path to the directory you want to zip. Usually `/workspace` or a specific subdirectory like `/workspace/my_app`.
- `output_filename` (optional): The name of the resulting zip file (without .zip extension).

### Best Practices
1.  **Cleanup**: Remove temporary files or `__pycache__` before exporting if possible (though not strictly required).
2.  **Documentation**: Ensure a `README.md` is included so the user knows how to run the project.
3.  **Dependencies**: Ensure `requirements.txt` or `package.json` is present.
4.  **Verification**: ALWAYS run a final test before exporting.

### Example Workflow
```
1. Write code...
2. Run tests... (Success)
3. Create README.md...
4. export_project({"source_path": "/workspace/my_app", "output_filename": "my_app_final"})
```
"""

EXPORT_PROJECT_SYSTEM_PROMPT = """
You have access to the `export_project` tool.

## Critical Rules:
1.  **Final Step Only**: Use this tool ONLY when the project is fully complete and tested.
2.  **Verify First**: Never export broken code. Run tests or verify functionality first.
3.  **Include Metadata**: Ensure the project has `README.md` and dependency files (`requirements.txt`, etc.).
4.  **Source Path**: Be careful with the `source_path`. It should point to the root of the project you created.
"""
