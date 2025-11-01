# OpenManus Filesystem Capabilities

## ✅ YES! Full Filesystem Access

OpenManus MCP server has **complete filesystem access** through two powerful tools:

---

## 🛠️ Tool 1: `str_replace_editor` - File Operations

### Capabilities

**View Files/Directories:**
```python
# View file contents (like cat -n)
await agent.call_tool("str_replace_editor",
    command="view",
    path="/path/to/file.py"
)

# View specific lines
await agent.call_tool("str_replace_editor",
    command="view",
    path="/path/to/file.py",
    view_range=[10, 50]  # Lines 10-50
)

# View directory structure (2 levels deep)
await agent.call_tool("str_replace_editor",
    command="view",
    path="/path/to/directory"
)
```

**Create New Files:**
```python
# Create a new file with content
await agent.call_tool("str_replace_editor",
    command="create",
    path="/path/to/new_file.py",
    file_text="print('Hello World')\n"
)
```

**Edit Files (String Replace):**
```python
# Replace text in file
await agent.call_tool("str_replace_editor",
    command="str_replace",
    path="/path/to/file.py",
    old_str="old_code_here",
    new_str="new_code_here"
)
```

**Insert Lines:**
```python
# Insert text after specific line
await agent.call_tool("str_replace_editor",
    command="insert",
    path="/path/to/file.py",
    insert_line=10,
    new_str="# New comment\nnew_code()\n"
)
```

**Undo Edits:**
```python
# Revert last edit
await agent.call_tool("str_replace_editor",
    command="undo_edit",
    path="/path/to/file.py"
)
```

### Features

- ✅ **View** files and directories
- ✅ **Create** new files
- ✅ **Edit** files with string replacement
- ✅ **Insert** lines at specific positions
- ✅ **Undo** last edit
- ✅ **Persistent state** across commands
- ✅ **Smart truncation** for large files
- ✅ **Sandbox support** (optional isolation)

---

## 🛠️ Tool 2: `bash` - Shell Commands

### Capabilities

**Execute Any Shell Command:**
```python
# List files
await agent.call_tool("bash",
    command="ls -la /home/thedoc/metagpt"
)

# Search files
await agent.call_tool("bash",
    command="find /path -name '*.py'"
)

# Grep search
await agent.call_tool("bash",
    command="grep -r 'search_term' /path/to/search"
)

# Create directories
await agent.call_tool("bash",
    command="mkdir -p /path/to/new/directory"
)

# Copy/move files
await agent.call_tool("bash",
    command="cp source.txt destination.txt"
)

# Run Python scripts
await agent.call_tool("bash",
    command="python script.py"
)

# Background processes
await agent.call_tool("bash",
    command="python server.py > server.log 2>&1 &"
)
```

### Features

- ✅ **Full shell access** - Any bash command
- ✅ **File operations** - cp, mv, rm, mkdir, etc.
- ✅ **Search** - find, grep, locate
- ✅ **Process management** - Run scripts, background jobs
- ✅ **Interactive commands** - Can send stdin to running processes
- ✅ **Timeout handling** - 120 second default timeout
- ✅ **Working directory** - Can specify where to run commands

---

## 🎯 Real-World Examples

### Example 1: Create a Python Project

```python
instruction = """
Create a new Python project:
1. Create directory structure: my_project/src, my_project/tests
2. Create main.py with a hello world function
3. Create requirements.txt with common packages
4. Create README.md with project description
"""

result = await agent.run(instruction)
```

**What happens:**
```bash
# Agent will use bash tool:
mkdir -p my_project/src my_project/tests

# Then use str_replace_editor to create files:
# my_project/src/main.py
# my_project/requirements.txt
# my_project/README.md
```

### Example 2: Search and Modify Code

```python
instruction = """
Find all Python files in /home/thedoc/metagpt that contain 'TODO'
and add a comment above each TODO with the current date
"""

result = await agent.run(instruction)
```

**What happens:**
```bash
# Agent uses bash to search:
grep -rn "TODO" /home/thedoc/metagpt --include="*.py"

# Then uses str_replace_editor to edit each file:
# Adds: # Added: 2025-10-31
#       # TODO: ...
```

### Example 3: Analyze Project Structure

```python
instruction = """
Analyze the MetaGPT project structure:
1. List all Python files
2. Count lines of code
3. Find the largest files
4. Create a summary report
"""

result = await agent.run(instruction)
```

**What happens:**
```bash
# Agent uses bash commands:
find /home/thedoc/metagpt -name "*.py" | wc -l
find /home/thedoc/metagpt -name "*.py" -exec wc -l {} + | sort -nr | head -10

# Then creates report with str_replace_editor:
# Creates: project_analysis.md
```

### Example 4: Setup Development Environment

```python
instruction = """
Setup a new development environment:
1. Create virtual environment
2. Install dependencies from requirements.txt
3. Create .env file with default values
4. Initialize git repository
"""

result = await agent.run(instruction)
```

**What happens:**
```bash
# Agent executes:
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
git init

# Creates .env file:
# Uses str_replace_editor to create .env
```

---

## 🔒 Safety Features

### Sandbox Mode (Optional)

```toml
# config.toml
[sandbox]
use_sandbox = true
image = "python:3.12-slim"
work_dir = "/workspace"
memory_limit = "1g"
cpu_limit = 2.0
timeout = 300
network_enabled = true
```

When enabled:
- ✅ Operations run in Docker container
- ✅ Isolated from host filesystem
- ✅ Resource limits enforced
- ✅ Network can be disabled

### Current Setup (No Sandbox)

```toml
[sandbox]
use_sandbox = false  # Direct filesystem access
```

**Why disabled:**
- Running locally for development
- Need access to real filesystem
- MetaGPT integration requires host access
- Faster execution

---

## 📊 What OpenManus Can Do

### File Operations
- ✅ Read any file
- ✅ Write new files
- ✅ Edit existing files
- ✅ Delete files (via bash)
- ✅ Copy/move files
- ✅ Create directories
- ✅ List directory contents

### Search Operations
- ✅ Find files by name
- ✅ Search file contents (grep)
- ✅ Recursive searches
- ✅ Pattern matching
- ✅ Line number tracking

### Code Operations
- ✅ View source code
- ✅ Edit code files
- ✅ Run Python scripts
- ✅ Install packages
- ✅ Execute tests
- ✅ Build projects

### System Operations
- ✅ Run shell commands
- ✅ Manage processes
- ✅ Check system info
- ✅ Network operations
- ✅ Git operations

---

## 🎮 How MetaGPT Uses This

### Integration Flow

```python
# MetaGPT agent needs to create a file
from metagpt_openmanus_integration import OpenManusAction

action = OpenManusAction()
result = await action.run("""
Create a new Python module at /home/thedoc/metagpt/my_module.py
with a function that processes data
""")
```

**Behind the scenes:**
1. MetaGPT → OpenManus MCP Agent
2. Agent → MCP Server
3. Server → `str_replace_editor` tool
4. Tool → Creates file on filesystem
5. Result → Back to MetaGPT

### Example: MetaGPT Software Company

```python
# MetaGPT generates code
# OpenManus writes it to filesystem
# MetaGPT reviews the files
# OpenManus edits based on feedback
# Repeat until complete
```

---

## 🚨 Important Notes

### Permissions

OpenManus runs with **your user permissions**:
- ✅ Can access any file you can access
- ✅ Can create files in any directory you can write to
- ❌ Cannot access root-protected files (unless you run as root)
- ❌ Cannot modify system files without sudo

### Best Practices

1. **Be specific with paths** - Use absolute paths
2. **Check before delete** - Bash tool can delete files permanently
3. **Use undo_edit** - If you make a mistake in editing
4. **Test in safe directory** - Try operations in /tmp first
5. **Review changes** - Use view command to verify edits

### Current Access

With your setup:
- ✅ Full access to `/home/thedoc/metagpt/`
- ✅ Full access to `/home/thedoc/` directory
- ✅ Can create files anywhere you have permissions
- ✅ Can run any command you can run in terminal

---

## 🎯 Comparison with Other Tools

### vs Traditional File APIs

**Traditional:**
```python
with open('file.txt', 'w') as f:
    f.write('content')
```

**OpenManus:**
```python
await agent.run("Create file.txt with content")
# Agent figures out how to do it
# Uses appropriate tool
# Handles errors
# Provides feedback
```

### vs Manual Coding

**Manual:**
- Write code to open file
- Handle exceptions
- Parse content
- Make changes
- Write back

**OpenManus:**
- Natural language instruction
- Agent handles implementation
- Automatic error handling
- Context-aware decisions

---

## 📚 Tool Comparison

| Feature | str_replace_editor | bash |
|---------|-------------------|------|
| View files | ✅ (formatted) | ✅ (raw) |
| Create files | ✅ | ✅ |
| Edit files | ✅ (precise) | ✅ (sed/awk) |
| Search | ❌ | ✅ (grep/find) |
| Undo | ✅ | ❌ |
| Directories | ✅ (view) | ✅ (full ops) |
| Processes | ❌ | ✅ |
| Best for | Code editing | System ops |

---

## 🎓 Summary

**OpenManus has FULL filesystem capabilities:**

✅ **Read** - Any file you can access  
✅ **Write** - Create new files anywhere  
✅ **Edit** - Modify existing files precisely  
✅ **Search** - Find files and content  
✅ **Execute** - Run any shell command  
✅ **Manage** - Create/delete/move files and directories  

**Perfect for MetaGPT integration:**
- MetaGPT plans what to do
- OpenManus executes filesystem operations
- Together they can build complete projects

**Safety:**
- Runs with your user permissions
- Optional sandbox mode available
- Undo capability for file edits
- All operations logged

---

**Last Updated**: October 31, 2025  
**Access Level**: Full user permissions  
**Sandbox**: Disabled (direct filesystem access)  
**Location**: `/home/thedoc/metagpt/` and anywhere you have access
