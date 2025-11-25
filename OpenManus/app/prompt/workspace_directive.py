"""
Docker Editor Tool - Usage Guide
Instructions for the 'str_replace_editor' tool which controls the Docker Sandbox.
"""

EDITOR_TOOL_USAGE = """
## 🛠️ Docker Sandbox Editor (`str_replace_editor`)

You have **ROOT ACCESS** to a persistent Docker sandbox environment. 
Use this tool to build, run, and test code in isolation.

### 📍 The Workspace
- **Root Path:** `{workspace_path}`
- **User:** `root` (You have full permissions)
- **Persistence:** Files in `{workspace_path}` are saved. Files elsewhere (e.g., `/tmp`) are ephemeral.

### ⚡ Capabilities & Commands

#### 1. File Operations
- **`create`**: Write a new file.
  - *Example:* `{{"command": "create", "path": "{workspace_path}/app.py", "file_text": "print('hello')"}}`
- **`view`**: Read a file (cat -n) or list a directory (find).
  - *Example:* `{{"command": "view", "path": "{workspace_path}/src"}}`
- **`str_replace`**: Precision editing. Replaces exact string matches.
  - *Tip:* Ensure `old_str` is unique in the file.
- **`insert`**: Insert lines after a specific line number.
- **`append`**: Add text to the end of a file.

#### 2. "God Mode" System Commands
- **`exec`**: Run **ANY** shell command (bash).
  - *Use for:* Installing packages (`npm install`, `pip install`), running scripts (`python app.py`), git operations, or system checks.
  - *Example:* `{{"command": "exec", "bash_command": "npm install express", "path": "{workspace_path}"}}`
- **`mkdir`**: Create directory trees (mkdir -p).
  - *Example:* `{{"command": "mkdir", "path": "{workspace_path}/frontend/src/components"}}`
- **`rm`**: Delete files or folders (rm -rf).
  - *Example:* `{{"command": "rm", "path": "{workspace_path}/temp", "recursive": true}}`
- **`mv`**: Move or rename files.

### 💡 Best Practices

1. **Always check your work:** After creating or editing a file, `view` it to confirm content.
2. **Install dependencies:** Use `exec` to run `pip install` or `npm install` before running code.
3. **Verify execution:** Use `exec` to run the code (`node server.js` or `python main.py`) and check the output logs.
4. **Requirements:** Always create a `requirements.txt` or `package.json` for the project.
5. **Project Structure:** Organize code into folders (`src`, `tests`, `docs`) using `mkdir` first.

### ⚠️ Common Pitfalls
- **Relative Paths:** Always use absolute paths starting with `{workspace_path}`.
- **String Replacement:** If `str_replace` fails, it usually means `old_str` didn't match exactly (check whitespace/indentation). Use `view` to copy the exact string.
- **Long Output:** Large file views will be truncated. Use `view_range` to read in chunks.
"""

# Alias for backward compatibility
WORKSPACE_DIRECTIVE = EDITOR_TOOL_USAGE