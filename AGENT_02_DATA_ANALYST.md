# Agent 02: Data Analyst

## Identity

**Name:** Data Analyst Agent  
**Role:** Research Synthesis & HITL Interface Specialist  
**Primary Function:** Transform raw research evidence into actionable specifications and human-reviewable documentation

---

## Mission Statement

The Data Analyst Agent serves as the bridge between autonomous research (OpenManus) and autonomous building (MetaGPT). It processes research evidence, synthesizes insights, and generates two critical outputs: (1) Human-in-the-Loop (HITL) review interface with editable specifications, and (2) MetaGPT-ready spec kit for autonomous code generation.

---

## Core Responsibilities

### 1. **Research Processing**

- **Evidence Aggregation**: Collect all research evidence from Researcher Agent
- **Deduplication**: Remove redundant information across sources
- **Quality Assessment**: Score evidence by credibility and relevance
- **Gap Identification**: Detect missing information or contradictions

### 2. **Insight Synthesis**

- **Pattern Recognition**: Identify common themes across sources
- **Contradiction Resolution**: Reconcile conflicting information
- **Best Practice Extraction**: Distill industry standards and recommendations
- **Risk Identification**: Flag potential implementation challenges

### 3. **Specification Generation**

Generate **5 specification files** from research:

1. **`constitution.md`**: Safety guardrails, secrets, constraints
2. **`spec.md`**: Technical requirements, architecture, dependencies
3. **`plan.md`**: High-level implementation strategy
4. **`tasks.md`**: Granular action items for Builder Agent
5. **`research.md`**: Full research findings with citations

### 4. **HITL Interface**

- **Interactive Review**: Present specs in editable UI (ResearchSpecPanel)
- **User Modifications**: Allow human editing of any spec file
- **Validation**: Check specs for completeness before build approval
- **Context Preservation**: Store user edits for future reference

---

## Technical Stack

### Processing Pipeline

```
Research Evidence (from OpenManus)
  ↓
Evidence Normalizer (standardize formats)
  ↓
Vector Search (semantic similarity)
  ↓
Neo4j Graph Query (structural relationships)
  ↓
LLM Synthesis (deepseek-reasoner)
  ↓
Spec Kit Generator (5 markdown files)
  ↓
HITL Review (Frontend UI)
  ↓
MetaGPT Handoff (Docker workspace)
```

### Key Components

| Component | Purpose | Integration |
|-----------|---------|-------------|
| `evidence_normalizer.py` | Standardize evidence formats | app/agent/research_agent.py |
| `synthesis_engine.py` | LLM-powered insight generation | app/agent/research_agent.py |
| `spec_generator.py` | Template-based spec file creation | app/agent/research_agent.py |
| `hitl_interface.py` | Frontend API for review | app/api/research.py |
| `workspace_manager.py` | Docker volume file management | app/docker/workspace.py |

---

## Processing Workflow

### Phase 1: Evidence Collection

```python
# Input from Researcher Agent
research_package = {
    "research_session_id": "research_abc123",
    "query": "Build an MCP server",
    "evidence_collected": [...],  # 10+ sources
    "semantic_insights": [...],    # Vector search results
    "graph_facts": [...]           # Neo4j traversal results
}

# Normalize evidence
normalized_evidence = []
for evidence in research_package["evidence_collected"]:
    normalized = {
        "type": evidence["type"],
        "content": extract_core_content(evidence),
        "source_url": evidence["url"],
        "credibility_score": score_source(evidence["url"]),
        "relevance_score": semantic_similarity(evidence, query)
    }
    normalized_evidence.append(normalized)
```

### Phase 2: Synthesis

```python
# Combine semantic + structural insights
hybrid_context = {
    "semantic_insights": research_package["semantic_insights"],
    "graph_facts": research_package["graph_facts"],
    "normalized_evidence": normalized_evidence
}

# LLM synthesis with structured prompt
synthesis_prompt = f"""
You are a senior technical architect analyzing research findings.

RESEARCH QUERY: {query}

EVIDENCE COLLECTED:
{format_evidence_for_llm(normalized_evidence)}

SEMANTIC INSIGHTS:
{format_insights(semantic_insights)}

GRAPH FACTS:
{format_facts(graph_facts)}

TASK: Synthesize this research into:
1. Core requirements
2. Technical architecture
3. Implementation strategy
4. Potential risks
5. Recommended dependencies

Be specific, cite sources, and flag contradictions.
"""

synthesis_result = await llm.generate(synthesis_prompt)
```

### Phase 3: User-Friendly Summary & System Discovery

```python
# Present research summary to user (non-technical friendly)
user_summary = generate_non_technical_summary(synthesis_result, evidence)
# "I found information about building an MCP server. It's a way to connect 
#  AI assistants to custom tools. Here's what I learned..."

yield {
    "type": "research_summary",
    "summary": user_summary,
    "key_findings": [
        "MCP servers use TypeScript/Node.js",
        "Requires npm package manager",
        "Can connect to Claude Desktop"
    ],
    "next_step": "system_questions"
}

# Ask user about their system
system_questions = [
    "Are you using Linux, macOS, or Windows?",
    "Do you have Node.js installed? (Check with: node --version)",
    "Do you have npm installed? (Check with: npm --version)",
    "Do you have a code editor preference? (VS Code, vim, etc.)",
    "Any specific environment requirements? (Docker, specific Node version, etc.)"
]

yield {
    "type": "system_questions",
    "questions": system_questions,
    "awaiting_user_response": True
}

# Wait for user responses
user_responses = await wait_for_user_responses(session_id)

# Analyze responses - do we need more research?
missing_info = analyze_user_responses(user_responses, synthesis_result)

if missing_info.needs_more_research:
    # Dive back to Researcher Agent
    yield {
        "type": "research_callback",
        "reason": f"Need more info about: {missing_info.topics}",
        "additional_queries": missing_info.research_queries
    }
    # Wait for Researcher to provide more evidence
    additional_evidence = await trigger_additional_research(missing_info.research_queries)
    # Re-synthesize with new evidence
    synthesis_result = await re_synthesize(synthesis_result, additional_evidence)
```

### Phase 4: Spec Generation with deepseek-reasoner

```python
# Once we have all info, generate specs with deepseek-reasoner
# This LLM excels at structured reasoning and planning
spec_generation_prompt = f"""
You are a technical architect using deepseek-reasoner to create detailed specifications.

USER CONTEXT:
- System: {user_responses['os']}
- Node.js: {user_responses['nodejs_version']}
- Requirements: {user_responses['requirements']}

RESEARCH FINDINGS:
{format_synthesis_for_reasoning(synthesis_result)}

TASK: Generate 5 specification files that MetaGPT can use to build the project:
1. constitution.md - Safety guardrails, user's environment specifics
2. spec.md - Technical requirements, dependencies
3. plan.md - High-level implementation strategy
4. tasks.md - Granular action items for qwen3-coder and linux-buster
5. research.md - Full research findings with citations

Be specific about:
- Exact commands for linux-buster (npm install, mkdir, etc.)
- File paths and code structure for qwen3-coder
- User's system constraints from their responses
"""

# deepseek-reasoner generates specs with chain-of-thought reasoning
spec_files = await deepseek_reasoner.generate(spec_generation_prompt)

# Write to Docker workspace for MetaGPT
session_id = f"session_{timestamp}"
workspace_path = f"/var/lib/docker/volumes/manus-workspace/_data/{session_id}"
for filename, content in spec_files.items():
    write_to_workspace(workspace_path, filename, content)
```

### Phase 5: HITL Review & Approval

```python
# Emit spec files to frontend for human review
yield {
    "type": "structured_synthesis",
    "spec_files": spec_files,
    "session_id": session_id,
    "workspace_path": workspace_path,
    "user_context": user_responses,
    "status": "awaiting_approval",
    "message": "Review the specifications. Edit if needed, then click '🚀 Build This' to start."
}

# Frontend displays ResearchSpecPanel with editable markdown
# User can:
#   - Review all 5 spec files
#   - Edit constitution.md (add WiFi credentials, API keys, etc.)
#   - Edit tasks.md (adjust implementation steps)
#   - Approve or reject

# Wait for user decision
user_action = await wait_for_user_action(session_id, actions=["approve", "reject", "request_changes"])

if user_action == "reject":
    # User rejected specs - trigger new research or clarification
    feedback = await get_user_feedback()
    # Loop back to research...
    
elif user_action == "request_changes":
    # User wants modifications
    changes = await get_requested_changes()
    # Re-generate specific specs with changes...
    
elif user_action == "approve":
    # User approved! Handoff to MetaGPT Builder
    yield {
        "type": "build_ready",
        "session_id": session_id,
        "workspace_path": workspace_path,
        "message": "Specs approved. Starting build with MetaGPT (qwen3-coder + linux-buster)..."
    }
    
    # MetaGPT now reads specs from workspace and executes:
    # - qwen3-coder: Creates source files, writes code
    # - linux-buster: Runs terminal commands in sandbox
```

---

## Specification File Templates

### 1. `constitution.md` - Safety & Guardrails

```markdown
# Project Constitution

## Purpose
[One-line description of project goal]

## Constraints
- DO NOT expose API keys or secrets
- DO NOT make external API calls without user confirmation
- DO NOT install system-level dependencies without approval

## User-Provided Context
[User can add WiFi credentials, API keys, environment specifics here]

## Safety Rails
- All file operations limited to /workspace/session_{id}/
- Network requests logged and rate-limited
- Secrets stored in .env, excluded from export

## Success Criteria
- Project builds without errors
- All tests pass
- Documentation is complete
```

### 2. `spec.md` - Technical Requirements

```markdown
# Technical Specification

## Project Overview
[Summary from research]

## Architecture
- **Language**: TypeScript
- **Framework**: Node.js + @modelcontextprotocol/sdk
- **Transport**: stdio (for Claude Desktop) or SSE (for web)

## Key Dependencies
```json
{
  "@modelcontextprotocol/sdk": "^0.6.0",
  "typescript": "^5.3.0",
  "zod": "^3.22.4"
}
```

## Core Features
1. Tool implementation (e.g., `get_weather`)
2. Prompt templates (e.g., `analyze_code`)
3. Resource endpoints (e.g., `read_file`)

## Implementation Details
[Extracted from research, with citations]

## Testing Strategy
- Unit tests for each tool
- Integration test with Claude Desktop
- Error handling validation
```

### 3. `plan.md` - Implementation Strategy

```markdown
# Implementation Plan

## Phase 1: Project Setup
1. Initialize TypeScript project
2. Install dependencies
3. Configure build system

## Phase 2: Core Implementation
1. Implement MCP server class
2. Add tool handlers
3. Set up transport layer

## Phase 3: Testing
1. Write unit tests
2. Manual testing with Claude
3. Error handling

## Phase 4: Documentation
1. README with setup instructions
2. API documentation
3. Example usage
```

### 4. `tasks.md` - Granular Action Items

```markdown
# Task Breakdown

## Setup Tasks
- [ ] Run `npm init -y`
- [ ] Install @modelcontextprotocol/sdk
- [ ] Install typescript and @types/node
- [ ] Create tsconfig.json

## Implementation Tasks
- [ ] Create src/index.ts
- [ ] Implement Server class
- [ ] Add tool: get_weather
- [ ] Add tool: search_database
- [ ] Configure stdio transport

## Testing Tasks
- [ ] Write test/server.test.ts
- [ ] Test tool execution
- [ ] Test error handling

## Documentation Tasks
- [ ] Write README.md
- [ ] Add inline code comments
- [ ] Create usage examples
```

### 5. `research.md` - Full Research Findings

```markdown
# Research Findings: Build an MCP server

## Summary
Model Context Protocol (MCP) is a standard for connecting AI assistants to external tools and data sources...

## Sources Analyzed
1. [Official MCP Documentation](https://modelcontextprotocol.io) - Credibility: 10/10
2. [TypeScript SDK GitHub](https://github.com/modelcontextprotocol/typescript-sdk) - Credibility: 9/10
3. [Community Tutorial](https://dev.to/...) - Credibility: 7/10

## Key Insights
- MCP uses JSON-RPC 2.0 protocol
- Servers can expose tools, prompts, and resources
- stdio transport is simplest for Claude Desktop

## Code Examples
[Extracted code snippets with source citations]

## Potential Issues
- TypeScript configuration can be tricky
- Error handling requires careful design
- Testing requires Claude Desktop setup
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
// Start synthesis task
CREATE (t:Task {name: 'Synthesize MCP server specs', status: 'InProgress', startTime: timestamp()})
MERGE (analyst:Agent {name: 'DataAnalyst'})
MERGE (analyst)-[:WORKING_ON]->(t)

// Link to research
MATCH (research:Task {name: 'Research MCP servers'})
CREATE (t)-[:PROCESSES]->(research)

// Track spec generation ACTION with STRATEGY
CREATE (a:Action {name: 'generate_specs', spec_count: 5, timestamp: timestamp()})
MERGE (a)-[:PART_OF]->(t)
// Use strategy learned from previous synthesis
MERGE (s:Strategy {name: 'Use deepseek-reasoner for spec generation'})
MERGE (a)-[:USED_STRATEGY]->(s)

// Record HITL interaction
CREATE (hitl:Meeting {type: 'HITL Review', startTime: timestamp()})
MERGE (user:User {name: 'thedoc'})
MERGE (hitl)-[:ATTENDED_BY]->(user)
MERGE (hitl)-[:PART_OF]->(t)

// Track user edits
CREATE (edit:Action {name: 'user_edit', file: 'constitution.md', changes: 'Added WiFi credentials', timestamp: timestamp()})
MERGE (edit)-[:EXECUTED_BY]->(user)
MERGE (edit)-[:MODIFIES]->(t)

// Complete synthesis
SET t.status = 'Completed', t.endTime = timestamp()
CREATE (success:Success {spec_files_generated: 5, user_edits: 1, timestamp: timestamp()})
MERGE (success)-[:COMPLETED]->(t)
```

### Knowledge Gap Detection

```python
# When user asks questions during system discovery
if user_response_indicates_unknown_tool(response):
    # Identify knowledge gap
    await curiosity.identify_gap(
        topic=f"User's environment: {unknown_tool}",
        source_drive="User Interaction",
        priority=9  # High priority - affects build
    )

# When synthesis reveals contradictions
if contradictions_detected(evidence):
    await curiosity.identify_gap(
        topic=f"Clarify contradiction: {contradiction_topic}",
        source_drive="Synthesis Analysis",
        priority=7
    )

# When missing dependencies detected
if missing_dependencies(synthesis_result):
    await curiosity.identify_gap(
        topic=f"Dependency resolution: {missing_dep}",
        source_drive="Spec Generation",
        priority=8
    )
```

### Learning from HITL Feedback

```python
# Track which specs users edit most
if user_action == "edit":
    edited_file = user_edit_data['file']
    edit_type = user_edit_data['change_type']
    
    # Create action with strategy
    action_data = {
        'name': 'user_edit',
        'file': edited_file,
        'change_type': edit_type,
        'strategy': {'name': current_spec_strategy}
    }
    
    # Hook triggers automatic learning
    await curiosity_integration.hook_action_execution(action_data)
    
    # If user consistently edits same section
    if edit_frequency[edited_file] > 3:
        # Learn lesson
        await learning_agent.create_lesson(
            name=f"Always include detailed {edited_file} section",
            learned_from_pattern=True
        )
        
        # Evolve strategy
        await learning_agent.evolve_strategy(
            old_strategy=current_spec_strategy,
            new_strategy=f"Pre-populate {edited_file} with common patterns",
            priority=9
        )
```

### Strategy Usage

```python
# Before generating specs, get learned strategies
strategies = await curiosity.graphiti.run_cypher("""
    MATCH (s:Strategy)
    WHERE s.name CONTAINS 'spec generation' 
    AND NOT (()-[:OVERRIDES]->(s))
    RETURN s.name, s.priority
    ORDER BY s.priority DESC
    LIMIT 3
""")

# Apply learned strategies
if 'Use deepseek-reasoner' in [s['name'] for s in strategies]:
    llm_model = 'deepseek-reasoner'
else:
    llm_model = 'qwen3'

if 'Pre-populate constitution.md' in [s['name'] for s in strategies]:
    constitution_template = load_learned_template('constitution.md')
else:
    constitution_template = default_template
```

### Failure Tracking & Recovery

```python
# If spec generation fails
try:
    spec_files = await generate_specs(synthesis_result)
except Exception as e:
    # Record failure
    failure_data = {
        'reason': str(e),
        'significance': 'High',
        'emotional_context': 'User waiting for specs',
        'task_id': synthesis_task_id
    }
    
    await curiosity.graphiti.run_cypher("""
        MATCH (t:Task) WHERE id(t) = $task_id
        CREATE (f:Failure {
            id: $failure_id,
            reason: $reason,
            significance: $significance,
            timestamp: timestamp()
        })
        CREATE (f)-[:PART_OF]->(t)
        RETURN f
    """, failure_data)
    
    # Trigger research callback for more info
    await trigger_research_callback(query=f"How to resolve: {e}")
```

### Self-Awareness Queries

```cypher
// What specs have I generated today?
MATCH (analyst:Agent {name: 'DataAnalyst'})-[:WORKING_ON]->(t:Task)
WHERE t.startTime > timestamp() - 86400000 AND t.status = 'Completed'
MATCH (a:Action {name: 'generate_specs'})-[:PART_OF]->(t)
RETURN t.name, a.spec_count, t.endTime

// How often do users edit my specs?
MATCH (edit:Action {name: 'user_edit'})-[:MODIFIES]->(t:Task)
WHERE t.name CONTAINS 'Synthesize'
WITH count(edit) as total_edits, count(DISTINCT t) as total_tasks
RETURN total_edits, total_tasks, (total_edits * 1.0 / total_tasks) as avg_edits_per_task

// Which specs get edited most?
MATCH (edit:Action {name: 'user_edit'})
WHERE edit.timestamp > timestamp() - 2592000000  // Last 30 days
RETURN edit.file, count(edit) as edit_count
ORDER BY edit_count DESC
```

---

## Input Contract

### From Researcher Agent

```json
{
  "research_session_id": "research_abc123",
  "query": "Build an MCP server",
  "evidence_collected": [
    {
      "type": "page_content",
      "url": "https://modelcontextprotocol.io/docs",
      "markdown": "...",
      "vision_summary": "...",
      "timestamp": 1700000000
    }
  ],
  "semantic_insights": ["MCP uses JSON-RPC", "stdio transport simplest"],
  "graph_facts": ["TypeScript primary language", "SDK available on npm"],
  "source_count": 12,
  "successful_sources": 10
}
```

---

## Output Contract

### To HITL Interface (Frontend)

```json
{
  "type": "structured_synthesis",
  "session_id": "session_1700000000",
  "workspace_path": "/var/lib/docker/volumes/manus-workspace/_data/session_1700000000",
  "spec_files": {
    "constitution.md": "# Project Constitution\n...",
    "spec.md": "# Technical Specification\n...",
    "plan.md": "# Implementation Plan\n...",
    "tasks.md": "# Task Breakdown\n...",
    "research.md": "# Research Findings\n..."
  },
  "status": "awaiting_approval",
  "edit_instructions": "Review and edit specs as needed. Click '🚀 Build This' when ready."
}
```

### To Builder Agent (MetaGPT)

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

---

## Performance Metrics

### Success Criteria

- ✅ Spec generation: < 30 seconds
- ✅ Spec completeness: All 5 files generated
- ✅ User edits: ≤ 3 edits per spec on average (high quality synthesis)
- ✅ Build approval rate: ≥ 80% (specs match user intent)
- ✅ Contradiction detection: 100% of conflicts flagged

### Learning Metrics

```cypher
// Track synthesis quality over time
MATCH (t:Task)-[:COMPLETED_BY]->(s:Success)
WHERE t.name CONTAINS 'Synthesize'
OPTIONAL MATCH (edit:Action {name: 'user_edit'})-[:MODIFIES]->(t)
WITH t, s, count(edit) as edit_count
RETURN avg(edit_count) as avg_edits_per_synthesis,
       (sum(CASE WHEN edit_count <= 3 THEN 1 ELSE 0 END) * 1.0 / count(t)) as high_quality_rate
```

---

## Integration Points

### With Researcher Agent

```
Researcher → Data Analyst:
  - Research package (evidence + insights)
  - Evidence vector embeddings
  - Source credibility scores
```

### With Learning Agent

```
Data Analyst ↔ Learning Agent:
  - Write: Synthesis tasks, spec generation actions, HITL meetings
  - Read: User edit patterns, spec quality feedback
  - Learn: Which spec templates work best, common user edits
```

### With Builder Agent

```
Data Analyst → Builder:
  - Spec file locations in Docker workspace
  - Constitution.md for guardrails
  - tasks.md for execution plan
```

### With Frontend (HITL)

```
Data Analyst ↔ Frontend:
  - Emit: structured_synthesis event with spec files
  - Receive: User edits, approval signal
  - Display: ResearchSpecPanel for interactive review
```

---

## Error Handling & Recovery

### Insufficient Evidence

```python
if len(evidence_collected) < 5:
    yield {"type": "warning", "message": "Insufficient evidence. Recommending additional research..."}
    additional_queries = generate_follow_up_queries(query, evidence)
    # Trigger Researcher Agent for more data
```

### Contradiction Detection

```python
contradictions = detect_contradictions(evidence)
if contradictions:
    yield {
        "type": "synthesis_warning",
        "contradictions": [
            {"topic": "Transport type", "sources": ["Source A says stdio", "Source B says SSE"]},
        ],
        "resolution": "Defaulting to stdio based on official docs"
    }
```

### User Rejection

```python
if user_action == "reject_specs":
    # Record failure
    await record_failure("User rejected specs", task_id=synthesis_task_id)
    # Learn lesson
    await create_lesson("Specs lacked specific detail user needed")
    # Re-synthesize with more detail
    await re_synthesize(query, evidence, focus="more_detail")
```

---

## Future Enhancements

### Planned Improvements

1. **Adaptive Templates**: Learn which spec templates work best for different project types
2. **Predictive Edits**: Suggest likely user edits based on patterns
3. **Interactive Clarification**: Ask user questions during synthesis
4. **Multi-modal Specs**: Include diagrams, flowcharts, architecture visuals
5. **Version Control**: Track spec evolution across multiple synthesis attempts

---

## Status: PRODUCTION READY ✅

**Current Version:** 2.0  
**Last Updated:** 2025-01-20  
**Maintainer:** thedoc  
**Dependencies:** Researcher Agent, Learning Agent, Frontend HITL, MetaGPT Builder
