# OpenManus Filesystem Commands and Operations — Verified Summary

> **Change Log:** Updated after auditing the code base (Nov 2, 2025). Corrected to include only ACTUALLY IMPLEMENTED and REGISTERED commands and endpoints.

## 1. Confirmed Filesystem Endpoints (REST & WebSocket)

All endpoints are implemented in `app/api_server.py` (lines 884‑1069) and operate inside the sandboxed `/workspace` volume.

| Method      | Path                    | Description | Source |
|-------------|------------------------|-------------|--------|
| `GET`       | `/api/files/tree`       | Recursive workspace tree (depth-limited) | `app/api_server.py:884` |
| `GET`       | `/api/files/list`       | Non-recursive directory listing | `app/api_server.py:934` |
| `GET`       | `/api/files/read`       | Read file contents | `app/api_server.py:963` |
| `POST`      | `/api/files/write`      | Write/overwrite file | `app/api_server.py:989` |
| `POST`      | `/api/files/create`     | Create file or directory | `app/api_server.py:1020` |
| `DELETE`    | `/api/files/delete`     | Remove file or directory | `app/api_server.py:1047` |
| `WEBSOCKET` | `/api/terminal-ws`      | Interactive shell in shared Docker container | `app/api_server.py:1544` |

## 2. Actually Registered MCP Tools

Registration happens in `app/mcp/server.py` (lines 31‑35). Only these 4 tools are exposed:

| Tool Name | Implementation Path | Key Operations |
|-----------|-------------------|----------------|
| `bash` | `app/tool/bash.py` | Execute bash commands in persistent sessions |
| `browser` | `app/tool/browser_use_tool.py` | Browser automation (includes downloads) |
| `editor` | `app/tool/str_replace_editor.py` | `view`, `create`, `str_replace`, `insert`, `undo_edit` |
| `terminate` | `app/tool/terminate.py` | End processes and cleanup |

**NOT REGISTERED:** `sandbox_files` tool exists in `app/tool/sandbox/sb_files_tool.py` but is never registered with MCP, so agents cannot call it directly.

## 3. Code Editing & File Manipulation via `editor` tool

- **Implementation**: `app/tool/str_replace_editor.py`
- **Operations**: `view`, `create`, `str_replace`, `insert`, `undo_edit`
- **Features**:
  - Line-numbered previews (`cat -n` style)
  - Large file truncation (~16 k characters)
  - Automatic parent directory creation
  - Edit history to support `undo_edit`
- **Usage**: Available as MCP `editor` tool

## 4. Terminal Capabilities via WebSocket `/api/terminal-ws`

- **Implementation**: `app/api_server.py:1544`
- **Environment**: Debian-based container, working directory `/workspace`
- **Features**:
  - Interactive shell in shared Docker container
  - Persistent sessions
  - Full access to all shell filesystem commands

### Common Terminal Commands:
```bash
pwd
ls -la
ls -lah /workspace
find . -maxdepth 3 -type f
find . -name '*.py' -print
grep -R "pattern" .
du -sh *
df -h
stat <path>
mkdir -p path/to/dir
touch <file>
cp -r source/ dest/
mv source dest
rm -i <file>
rm -rf <dir>
tree -L 2  # install if missing
```

## 5. File Transfer and Browser Operations

### 5.1 Browser Tool Capabilities (`browser` MCP tool)
- **File Downloads**: Automatic file download handling
- **Content Extraction**: Extract and save web content to files
- **Form Automation**: File upload through web forms
- **Implementation**: `app/tool/browser_use_tool.py`

### 5.2 Bash Tool Capabilities (`bash` MCP tool)
- **File Operations**: Full access to all shell filesystem commands
- **Session Management**: Maintains shell state between calls
- **Implementation**: `app/tool/bash.py`

## 6. Security and Operational Restrictions

### 6.1 Security Restrictions
- **Path Isolation**: All sandbox operations restricted to `/workspace` directory
- **File Exclusions**: Automatic filtering of sensitive files:
  - System files: `.DS_Store`, `.gitignore`
  - Build artifacts: `package-lock.json`, `dist/`, `build/`
  - Binary files: Images, databases, compiled files
- **Path Traversal Prevention**: Protection against directory traversal attacks

### 6.2 Operational Limitations
- **Content Size**: File content truncated at 16,000 characters
- **Timeout Controls**: Command execution timeouts (default 120 seconds)
- **Session Limits**: Shell session cleanup required
- **Memory Limits**: Sandbox container memory restrictions

### 6.3 Environment Constraints
- **Container-Based**: All operations run in Docker containers
- **Network Isolation**: Default no-network mode with optional bridge
- **Resource Limits**: CPU and memory constraints per container
- **Persistent Volumes**: Host directory mapping for workspace

## 7. Practical Usage Examples

### 7.1 File Operations
```bash
# Via REST API
GET /api/files/list?path=/workspace
GET /api/files/read?path=/workspace/README.md
POST /api/files/write (with JSON body containing path and content)
POST /api/files/create (with JSON body for new files/directories)
DELETE /api/files/delete?path=/workspace/old_file.txt

# Via MCP editor tool
editor create "/workspace/README.md" "# Project Name"
editor view "/workspace/src/main.py" [1, 20]
editor str_replace "/workspace/src/main.py" "old_func" "new_func"
```

### 7.2 Terminal Operations
```bash
# Via WebSocket /api/terminal-ws
# Full bash command execution in persistent sessions
mkdir -p /workspace/{src,tests,docs}
find /workspace -name "*.py" -exec grep -l "TODO" {} \;
pip install -r /workspace/requirements.txt
```

### 7.3 Browser Operations
```python
# Via MCP browser tool
browser search_and_download("https://example.com", "downloads folder")
browser extract_content("https://example.com", "/workspace/page.html")
```

## 8. Quick Reference

### 8.1 Available Tools by Operation Type
| Tool | Create | Read | Edit | Delete | Execute | Browse |
|------|--------|------|------|--------|---------|--------|
| `editor` (MCP) | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `bash` (MCP) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| `browser` (MCP) | ❌ | ✅ | ❌ | ❌ | ❌ | ✅ |
| `terminate` (MCP) | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |

### 8.2 File Operations via REST API
| Endpoint | Method | Purpose | Implementation |
|----------|--------|---------|----------------|
| `/api/files/tree` | GET | Recursive directory tree | `app/api_server.py:884` |
| `/api/files/list` | GET | Non-recursive listing | `app/api_server.py:934` |
| `/api/files/read` | GET | Read file contents | `app/api_server.py:963` |
| `/api/files/write` | POST | Write/overwrite file | `app/api_server.py:989` |
| `/api/files/create` | POST | Create file/directory | `app/api_server.py:1020` |
| `/api/files/delete` | DELETE | Remove file/directory | `app/api_server.py:1047` |
| `/api/terminal-ws` | WEBSOCKET | Interactive shell | `app/api_server.py:1544` |

## 9. Implementation Files for Reference

- `app/api_server.py` — Authoritative definition of all REST + WebSocket endpoints (lines 884‑1069, 1544)
- `app/mcp/server.py` — MCP tool registry with exactly 4 registered tools (lines 31‑35)
- `app/tool/str_replace_editor.py` — File editing tool implementation
- `app/tool/bash.py` — Bash command execution tool
- `app/tool/browser_use_tool.py` — Browser automation tool
- `app/tool/terminate.py` — Process termination tool

This documentation accurately reflects the OpenManus filesystem capabilities as implemented and registered in the codebase as of Nov 2, 2025.