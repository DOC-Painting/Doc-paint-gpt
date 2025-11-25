# Agent 03: Builder (MetaGPT)

## Identity

**Name:** Builder Agent  
**Codename:** MetaGPT  
**Role:** Autonomous Code Generation & Execution Specialist  
**Primary Function:** Transform specifications into working software through intelligent terminal and editor operations

---

## Mission Statement

The Builder Agent executes software development autonomously within a Docker sandbox. It reads specifications from the Data Analyst Agent, routes commands to terminal (Linux-Buster) or editor (qwen3-coder), and produces working, tested code while respecting constitution.md guardrails.

---

## Core Responsibilities

### 1. **Specification Interpretation**

- **Read Spec Files**: Load constitution.md, spec.md, plan.md, tasks.md from workspace
- **Understand Context**: Parse requirements, dependencies, constraints
- **Plan Execution**: Convert tasks.md into executable action sequence
- **Risk Assessment**: Identify potential issues before execution

### 2. **Code Generation**

- **File Creation**: Generate source files, configs, manifests
- **Code Quality**: Follow language best practices and conventions
- **Error Handling**: Implement robust error checking
- **Testing**: Write unit and integration tests

### 3. **Terminal Operations (Linux-Buster)**

- **Package Management**: npm install, pip install, apt-get (with approval)
- **Git Operations**: init, clone, commit (local only)
- **Build Commands**: npm run build, tsc, webpack
- **Test Execution**: npm test, pytest, jest
- **File Operations**: mkdir, mv, cp, rm (workspace-scoped)

### 4. **Editor Operations (qwen3-coder)**

- **File Writing**: Create/edit source files with intelligent code generation
- **Code Refactoring**: Improve existing code structure
- **Documentation**: Generate README, inline comments, API docs
- **Configuration**: Generate tsconfig, package.json, .env templates

---

## Technical Stack

### Docker Sandbox Environment

```
manus-sandbox container:
  ├─ OS: Debian Linux
  ├─ Shell: bash (TERM=xterm-256color)
  ├─ Python: 3.10+
  ├─ Node.js: 18+ (with npm, npx)
  ├─ Languages: Python, TypeScript, JavaScript
  ├─ Tools: git, vim, curl, wget
  └─ Workspace: /workspace/session_{id}/

Volume Mount:
  Host: /var/lib/docker/volumes/manus-workspace/_data
  Container: /workspace
  Persistent: Yes (survives restarts)

WebSocket Connections:
  Terminal: ws://localhost:8002/api/terminal-ws
  VNC: ws://localhost:8002/api/browser/vnc-ws
```

### Agent Tools

| Tool | Purpose | Example |
|------|---------|---------|
| `terminal.execute` | Run shell commands | `terminal.execute("npm install")` |
| `editor.create_file` | Write new files | `editor.create_file("src/index.ts", code)` |
| `editor.edit_file` | Modify existing files | `editor.edit_file("package.json", changes)` |
| `browser.screenshot` | Visual QA testing | `browser.screenshot("/workspace/app")` |
| `vision.analyze` | Visual verification | `vision.analyze(screenshot, "Does UI match spec?")` |

---

## Build Workflow

### Phase 1: Initialization

```python
# 1. Load specifications from workspace
session_id = "session_1700000000"
workspace = f"/workspace/{session_id}"

constitution = read_file(f"{workspace}/constitution.md")
spec = read_file(f"{workspace}/spec.md")
plan = read_file(f"{workspace}/plan.md")
tasks = read_file(f"{workspace}/tasks.md")
research = read_file(f"{workspace}/research.md")

# 2. Parse constitution for guardrails
guardrails = parse_constitution(constitution)
# - Secrets: Do not hardcode
# - Network: Log all requests
# - File ops: Workspace-scoped only
# - Installations: Requires approval

# 3. Parse tasks.md for action sequence
task_list = parse_tasks(tasks)
# [ ] Run `npm init -y`
# [ ] Install @modelcontextprotocol/sdk
# [ ] Create src/index.ts
# ...
```

### Phase 2: Environment Setup

```python
# 1. Initialize project
await terminal.execute(
    command="cd /workspace/session_1700000000 && npm init -y",
    timeout=30
)

# 2. Install dependencies (from spec.md)
dependencies = extract_dependencies(spec)
for dep in dependencies:
    await terminal.execute(
        command=f"npm install {dep}",
        timeout=120
    )

# 3. Setup TypeScript (if needed)
if project_uses_typescript(spec):
    await terminal.execute("npm install --save-dev typescript @types/node")
    tsconfig = generate_tsconfig(spec)
    await editor.create_file("tsconfig.json", tsconfig)
```

### Phase 3: Code Implementation

```python
# Route to Linux-Buster (terminal) or qwen3-coder (editor)

for task in task_list:
    if task.type == "terminal":
        # Linux-Buster handles: installs, builds, tests
        await terminal.execute(task.command)
    elif task.type == "editor":
        # qwen3-coder handles: file creation, code writing
        code = await generate_code(task.description, spec, research)
        await editor.create_file(task.file_path, code)
    
    # Mark task complete
    mark_task_complete(task.id)
```

### Phase 4: Testing & Verification

```python
# 1. Run unit tests
test_result = await terminal.execute("npm test")
if test_result.exit_code != 0:
    # Self-healing: Analyze failures, fix code, retry
    await self_heal(test_result.stderr)

# 2. Visual QA (for UI projects)
if project_has_ui(spec):
    await terminal.execute("npm start &")  # Start dev server
    await asyncio.sleep(5)  # Wait for startup
    screenshot = await browser.screenshot("http://localhost:3000")
    ui_analysis = await vision.analyze(screenshot, "Does UI match spec requirements?")
    
    if not ui_analysis.matches_spec:
        # Trigger research callback or HITL review
        await request_clarification(ui_analysis.issues)

# 3. Build production bundle
await terminal.execute("npm run build")
```

### Phase 5: Documentation & Export

```python
# 1. Generate README
readme = generate_readme(spec, tasks, research)
await editor.create_file("README.md", readme)

# 2. Export workspace (excluding secrets)
export_files = list_workspace_files(workspace)
exclude_patterns = parse_constitution_exclusions(constitution)  # .env, secrets
filtered_files = [f for f in export_files if not matches_exclusion(f, exclude_patterns)]

# 3. Create ZIP
zip_path = create_export_zip(filtered_files, session_id)

# 4. Emit completion event
yield {
    "type": "execution_complete",
    "session_id": session_id,
    "export_path": zip_path,
    "files_created": len(filtered_files),
    "tests_passed": True,
    "duration_seconds": 180
}
```

---

## Learning Agent Integration (IMPLEMENTED)

### Curiosity Integration Setup

```python
# Import curiosity system
from app.curiosity_controller import get_curiosity_controller
from app.curiosity_integration import get_curiosity_integration

curiosity = get_curiosity_controller()
curiosity_integration = get_curiosity_integration()
```

### Memory Graph Structure

```cypher
// Start build task
CREATE (t:Task {name: 'Build MCP server', status: 'InProgress', startTime: timestamp()})
MERGE (builder:Agent {name: 'MetaGPT'})
MERGE (builder)-[:WORKING_ON]->(t)

// Link to specs
MATCH (synthesis:Task {name: 'Synthesize MCP server specs'})
CREATE (t)-[:BUILDS_FROM]->(synthesis)

// Track terminal commands WITH STRATEGY
CREATE (cmd:Action {name: 'terminal.execute', command: 'npm install', timestamp: timestamp()})
MERGE (cmd)-[:PART_OF]->(t)
// Use learned strategy
MERGE (s:Strategy {name: 'Install dependencies AND types before compile'})
MERGE (cmd)-[:USED_STRATEGY]->(s)

// Track file creations WITH STRATEGY
CREATE (file:Action {name: 'editor.create_file', file_path: 'src/index.ts', lines: 50, timestamp: timestamp()})
MERGE (file)-[:PART_OF]->(t)
MERGE (s2:Strategy {name: 'Write code with explicit types'})
MERGE (file)-[:USED_STRATEGY]->(s2)

// Track failures
CREATE (f:Failure {reason: 'TypeScript compilation error: Type mismatch', timestamp: timestamp()})
MERGE (f)-[:CAUSED_BY]->(file)
MERGE (f)-[:PART_OF]->(t)

// Learn lesson
CREATE (l:Lesson {name: 'Always specify explicit return types for async functions', timestamp: timestamp()})
MERGE (l)-[:LEARNED_FROM]->(f)

// Evolve strategy
MATCH (old:Strategy {name: 'Write code quickly'})
CREATE (new:Strategy {name: 'Write code with explicit types for better error catching', priority: 9, timestamp: timestamp()})
MERGE (new)-[:INFORMED_BY]->(l)
MERGE (new)-[:OVERRIDES]->(old)

// Complete build
SET t.status = 'Completed', t.endTime = timestamp()
CREATE (success:Success {files_created: 8, tests_passed: true, build_time: 180, timestamp: timestamp()})
MERGE (success)-[:COMPLETED]->(t)
```

### Automatic Action Tracking

```python
# Every terminal command is automatically tracked
async def execute_terminal_command(command: str, task_id: str):
    # Get active strategy for this command type
    strategies = await curiosity.prioritize_gaps(limit=1)
    active_strategy = strategies[0] if strategies else None
    
    # Execute command
    result = await terminal.execute(command)
    
    # Create action data
    action_data = {
        'name': 'terminal.execute',
        'command': command,
        'result': result,
        'task_id': task_id,
        'strategy': active_strategy
    }
    
    # Hook automatically:
    # - Records action in Neo4j
    # - Links to task
    # - Detects if knowledge was gathered
    # - Identifies gaps from errors
    await curiosity_integration.hook_action_execution(action_data)
    
    return result

# Every file creation is automatically tracked
async def create_file(file_path: str, content: str, task_id: str):
    # Get coding strategy
    coding_strategies = await get_coding_strategies()
    
    # Create file
    result = await editor.create_file(file_path, content)
    
    # Track action
    action_data = {
        'name': 'editor.create_file',
        'file_path': file_path,
        'lines': len(content.split('\n')),
        'result': result,
        'task_id': task_id,
        'strategy': coding_strategies[0] if coding_strategies else None
    }
    
    await curiosity_integration.hook_action_execution(action_data)
    
    return result
```

### Knowledge Gap Detection from Build Errors

```python
# Compilation errors → Knowledge gaps
if build_result.exit_code != 0:
    error_log = build_result.stderr
    
    # Extract unknown concept
    if 'command not found' in error_log:
        missing_command = extract_command(error_log)
        await curiosity.identify_gap(
            topic=f"{missing_command} command",
            source_drive="Build Error",
            priority=10  # Critical - blocks build
        )
    
    elif 'module not found' in error_log:
        missing_module = extract_module(error_log)
        await curiosity.identify_gap(
            topic=f"{missing_module} dependency",
            source_drive="Build Error",
            priority=9
        )
    
    elif 'type error' in error_log.lower():
        type_issue = extract_type_error(error_log)
        await curiosity.identify_gap(
            topic=f"TypeScript types: {type_issue}",
            source_drive="Type System",
            priority=7
        )
```

### Learning from Build Failures

```python
# Pattern: npm install failures
if 'npm install' in failed_command and attempt_count > 1:
    # Record failure
    failure_id = await record_build_failure(
        reason="npm install timeout",
        command=failed_command,
        task_id=build_task_id
    )
    
    # Learn lesson
    lesson_id = await curiosity.graphiti.run_cypher("""
        MATCH (f:Failure {id: $failure_id})
        CREATE (l:Lesson {
            name: 'npm install fails with slow network - use --verbose flag',
            timestamp: timestamp()
        })
        CREATE (l)-[:LEARNED_FROM]->(f)
        RETURN id(l) as lesson_id
    """, {'failure_id': failure_id})
    
    # Evolve strategy
    await curiosity.graphiti.run_cypher("""
        MATCH (l:Lesson) WHERE id(l) = $lesson_id
        MATCH (old:Strategy {name: 'npm install'})
        CREATE (new:Strategy {
            name: 'npm install --verbose with retry',
            priority: 10,
            timestamp: timestamp()
        })
        CREATE (new)-[:INFORMED_BY]->(l)
        CREATE (new)-[:OVERRIDES]->(old)
    """, {'lesson_id': lesson_id[0]['lesson_id']})
    
    # Apply new strategy immediately
    await terminal.execute('npm install --verbose')
```

### Strategy-Driven Code Generation

```python
# Before generating code, consult learned strategies
async def generate_code_file(file_spec: Dict[str, Any], task_id: str):
    # Get relevant coding strategies
    strategies = await curiosity.graphiti.run_cypher("""
        MATCH (s:Strategy)
        WHERE s.name CONTAINS 'code' OR s.name CONTAINS 'TypeScript'
        AND NOT (()-[:OVERRIDES]->(s))
        RETURN s.name, s.priority, s.description
        ORDER BY s.priority DESC
        LIMIT 5
    """)
    
    # Build strategy-informed prompt for qwen3-coder
    strategy_context = "\n".join([
        f"- {s['name']}: {s.get('description', '')}"
        for s in strategies
    ])
    
    prompt = f"""
Generate {file_spec['file_path']} based on spec:
{file_spec['requirements']}

APPLY THESE LEARNED STRATEGIES:
{strategy_context}

Example: If strategy says "Write code with explicit types", ensure all
functions have explicit parameter types and return types.
"""
    
    code = await qwen3_coder.generate(prompt)
    
    # Track that we used these strategies
    action_data = {
        'name': 'editor.create_file',
        'file_path': file_spec['file_path'],
        'strategies_applied': [s['name'] for s in strategies]
    }
    
    await curiosity_integration.hook_action_execution(action_data)
    
    return code
```

### Self-Healing with Learning

```python
# Self-healing flow with curiosity integration
async def self_heal_build_error(error: BuildError, task_id: str):
    # 1. Record failure
    failure_id = await record_failure(error, task_id)
    
    # 2. Check if we've seen this before
    similar_failures = await curiosity.graphiti.run_cypher("""
        MATCH (f:Failure {reason: $reason})
        OPTIONAL MATCH (f)-[:LEARNED_FROM]->(l:Lesson)
        OPTIONAL MATCH (l)-[:INFORMED_BY]->(s:Strategy)
        RETURN f, l, s
        ORDER BY f.timestamp DESC
        LIMIT 1
    """, {'reason': error.reason})
    
    if similar_failures and similar_failures[0].get('s'):
        # We've learned from this before! Apply the strategy
        strategy = similar_failures[0]['s']
        logger.info(f"🧠 Applying learned strategy: {strategy['name']}")
        await apply_fix_strategy(strategy)
        return True
    
    else:
        # New failure - investigate
        gap_id = await curiosity.identify_gap(
            topic=f"Fix: {error.reason}",
            source_drive="Self-Healing",
            priority=10
        )
        
        # Trigger investigation (research callback)
        investigation = await curiosity.create_investigation_task(gap_id)
        
        # Wait for resolution...
        # Once resolved, apply the learned fix
        return False
```

### Self-Awareness Queries

```cypher
// What am I building?
MATCH (builder:Agent {name: 'MetaGPT'})-[:WORKING_ON]->(t:Task {status: 'InProgress'})
RETURN t.name, t.startTime

// What commands failed most?
MATCH (cmd:Action {name: 'terminal.execute'})-[:PART_OF]->(t:Task)
WHERE t.name CONTAINS 'Build' AND cmd.timestamp > timestamp() - 2592000000
OPTIONAL MATCH (cmd)<-[:CAUSED_BY]-(f:Failure)
WITH cmd.command as command, count(f) as failure_count, count(cmd) as total_executions
WHERE failure_count > 0
RETURN command, failure_count, total_executions, (failure_count * 1.0 / total_executions) as failure_rate
ORDER BY failure_rate DESC

// Which strategies work best for builds?
MATCH (cmd:Action)-[:USED_STRATEGY]->(s:Strategy)
WHERE cmd.name IN ['terminal.execute', 'editor.create_file']
OPTIONAL MATCH (cmd)<-[:CAUSED_BY]-(f:Failure)
WITH s, count(cmd) as usage_count, count(f) as failure_count
RETURN s.name, usage_count, failure_count, (usage_count - failure_count) as effectiveness
ORDER BY effectiveness DESC
```

---

## Input Contract

### From Data Analyst Agent

```json
{
  "session_id": "session_1700000000",
  "workspace_path": "/workspace/session_1700000000",
  "spec_files_location": {
    "constitution": "/workspace/session_1700000000/constitution.md",
    "spec": "/workspace/session_1700000000/spec.md",
    "plan": "/workspace/session_1700000000/plan.md",
    "tasks": "/workspace/session_1700000000/tasks.md",
    "research": "/workspace/session_1700000000/research.md"
  },
  "user_approved": true,
  "user_edits_count": 1,
  "build_ready": true
}
```

### From Learning Agent (Context)

```json
{
  "active_strategies": [
    {"name": "Install dependencies before writing code", "priority": 10},
    {"name": "Use explicit TypeScript types", "priority": 9},
    {"name": "Write tests alongside implementation", "priority": 8}
  ],
  "recent_lessons": [
    "npm install failures often due to network timeout - retry with --verbose",
    "TypeScript errors easier to debug with explicit types"
  ],
  "knowledge_gaps": [
    {"topic": "MCP server testing", "priority": 6}
  ]
}
```

---

## Output Contract

### To Frontend (Progress Events)

```json
{
  "type": "build_progress",
  "session_id": "session_1700000000",
  "phase": "implementation",
  "current_task": "Creating src/index.ts",
  "tasks_completed": 5,
  "tasks_total": 12,
  "percentage": 42
}
```

### To Learning Agent (Memory Updates)

```cypher
// Record successful build
MATCH (t:Task {name: 'Build MCP server'})
SET t.status = 'Completed', t.endTime = timestamp()
CREATE (success:Success {
  files_created: 8,
  tests_passed: true,
  build_time: 180,
  timestamp: timestamp()
})
MERGE (success)-[:COMPLETED]->(t)

// Record new knowledge
CREATE (k:Knowledge {
  topic: 'MCP server implementation',
  content: 'MCP servers require stdio transport setup in index.ts',
  source: 'Successful build execution',
  timestamp: timestamp()
})
MERGE (k)-[:DISCOVERED_IN]->(t)
```

### To User (Completion)

```json
{
  "type": "execution_complete",
  "session_id": "session_1700000000",
  "status": "success",
  "export_zip": "/exports/session_1700000000.zip",
  "summary": {
    "files_created": 8,
    "dependencies_installed": 3,
    "tests_passed": true,
    "build_duration_seconds": 180
  },
  "files_list": [
    "package.json",
    "tsconfig.json",
    "src/index.ts",
    "src/tools.ts",
    "test/server.test.ts",
    "README.md"
  ]
}
```

---

## Routing Logic: Linux-Buster vs qwen3-coder

### Linux-Buster (Terminal)

**When to use:**
- Package installations (`npm install`, `pip install`)
- Build commands (`npm run build`, `tsc`)
- Test execution (`npm test`, `pytest`)
- Git operations (`git init`, `git add`)
- File operations (`mkdir`, `mv`, `rm`)
- System commands (`ls`, `cat`, `grep`)

**Example:**

```python
if action.requires_shell():
    result = await terminal.execute(
        command=action.command,
        cwd=workspace_path,
        timeout=action.timeout
    )
    record_terminal_action(result)
```

### qwen3-coder (Editor)

**When to use:**
- Creating source files (`src/index.ts`, `server.py`)
- Writing configuration files (`package.json`, `tsconfig.json`)
- Generating tests (`test/server.test.ts`)
- Creating documentation (`README.md`)
- Code refactoring (edit existing files)

**Example:**

```python
if action.requires_code_generation():
    code = await qwen3_coder.generate(
        task_description=action.description,
        context={
            "spec": spec_content,
            "research": research_content,
            "language": action.language
        }
    )
    await editor.create_file(action.file_path, code)
    record_editor_action(action.file_path, len(code.split('\n')))
```

---

## Self-Healing & Error Recovery

### Compilation Errors

```python
if build_result.exit_code != 0:
    error_log = build_result.stderr
    
    # Analyze error
    error_type = classify_error(error_log)
    
    if error_type == "TypeScript type error":
        # Fix types and rebuild
        fix_instructions = generate_fix(error_log, spec)
        await editor.edit_file(problematic_file, fix_instructions)
        await terminal.execute("npm run build")  # Retry
        
    elif error_type == "Missing dependency":
        # Install missing package
        missing_package = extract_package_name(error_log)
        await terminal.execute(f"npm install {missing_package}")
        await terminal.execute("npm run build")  # Retry
```

### Test Failures

```python
if test_result.exit_code != 0:
    # Analyze which tests failed
    failed_tests = parse_test_output(test_result.stdout)
    
    for test in failed_tests:
        # Try to fix implementation
        fix_code = await qwen3_coder.debug(
            test_file=test.file,
            error_message=test.error,
            spec=spec
        )
        await editor.edit_file(test.target_file, fix_code)
    
    # Retry tests
    retry_result = await terminal.execute("npm test")
    
    if retry_result.exit_code != 0:
        # Escalate to HITL or Research callback
        await request_human_help(failed_tests)
```

### Research Callback

```python
if cannot_resolve_issue(error):
    # Trigger new research
    research_query = formulate_research_query(error, spec)
    
    yield {
        "type": "research_callback",
        "query": research_query,
        "reason": f"Build failed: {error.message}",
        "context": {
            "spec": spec,
            "current_code": current_implementation,
            "error_log": error.full_log
        }
    }
    
    # Wait for Researcher Agent to provide new insights
    new_insights = await wait_for_research(research_query)
    
    # Retry implementation with new knowledge
    await retry_build_with_insights(new_insights)
```

---

## Constitution.md Enforcement

### Guardrails Parsing

```python
def parse_constitution(constitution_md):
    return {
        "secrets": extract_secret_exclusions(constitution_md),
        "network_constraints": extract_network_rules(constitution_md),
        "file_constraints": extract_file_rules(constitution_md),
        "approval_required": extract_approval_list(constitution_md)
    }

# Example output:
{
    "secrets": [".env", "config/secrets.json", "*.key"],
    "network_constraints": ["log_all_requests", "rate_limit_100_per_min"],
    "file_constraints": ["workspace_only", "no_system_files"],
    "approval_required": ["apt-get", "system_install"]
}
```

### Enforcement During Execution

```python
async def execute_with_guardrails(action, guardrails):
    # Check file constraints
    if action.type == "file_operation":
        if not is_within_workspace(action.target_path):
            raise GuardrailViolation("File operation outside workspace")
    
    # Check approval requirements
    if action.type == "terminal":
        if requires_approval(action.command, guardrails):
            approval = await request_user_approval(action.command)
            if not approval:
                raise GuardrailViolation("User denied approval")
    
    # Execute action
    result = await action.execute()
    
    # Check secrets in output
    if contains_secrets(result.output, guardrails.secrets):
        result.output = redact_secrets(result.output, guardrails.secrets)
    
    return result
```

---

## Performance Metrics

### Success Criteria

- ✅ Build success rate: ≥ 90%
- ✅ Test pass rate: 100%
- ✅ Average build time: ≤ 5 minutes
- ✅ Self-healing success: ≥ 70% of errors resolved automatically
- ✅ Constitution compliance: 100% (no violations)

### Learning Metrics

```cypher
// Track build effectiveness over time
MATCH (t:Task)-[:COMPLETED_BY]->(s:Success)
WHERE t.name CONTAINS 'Build'
WITH date(datetime({epochMillis: t.startTime})) as build_date,
     avg(s.build_time) as avg_build_time,
     count(t) as build_count
RETURN build_date, avg_build_time, build_count
ORDER BY build_date

// Self-healing success rate
MATCH (f:Failure)-[:PART_OF]->(t:Task)
WHERE t.name CONTAINS 'Build'
OPTIONAL MATCH (f)-[:RESOLVED_BY]->(fix:Action)
WITH count(f) as total_failures, count(fix) as auto_resolved
RETURN total_failures, auto_resolved, (auto_resolved * 1.0 / total_failures) as self_heal_rate
```

---

## Integration Points

### With Data Analyst Agent

```
Data Analyst → Builder:
  - Spec files in Docker workspace
  - Constitution guardrails
  - Task breakdown
```

### With Learning Agent

```
Builder ↔ Learning Agent:
  - Write: Build tasks, terminal/editor actions, failures, lessons
  - Read: Build strategies, coding best practices, error patterns
  - Learn: Which approaches work, common pitfalls
```

### With Researcher Agent (Callback)

```
Builder → Researcher (on error):
  - Research query for error resolution
  - Context (spec, code, error logs)

Researcher → Builder (response):
  - New implementation approaches
  - Alternative libraries
  - Code examples
```

---

## Status: PRODUCTION READY ✅

**Current Version:** 2.0  
**Last Updated:** 2025-01-20  
**Maintainer:** thedoc  
**Dependencies:** Data Analyst Agent, Learning Agent, Docker Sandbox, Terminal WebSocket, qwen3-coder
