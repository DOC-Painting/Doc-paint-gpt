# Comprehensive OpenManus + MetaGPT System Architecture - Final Corrected Implementation

## High-Level Architecture Overview

![Three-Loop System Architecture](/home/thedoc/Pictures/programimage.png)

### The Complete System: Three Interconnected Loops

🟢 **Research Loop (Left - GREEN)**

- OpenManus performs web research, SERP parsing, DOM extraction
- Browser automation with Rango hints overlay
- Vision analysis (qwen3-vl) for screenshot understanding
- **Feeds into →** Data Analyst & Insights Engine

🟣 **Data Analyst & Insights Engine (CENTER - PURPLE)**

- Synthesizes research data into structured specifications
- Generates 5 spec files (constitution.md, spec.md, plan.md, tasks.md, research.md)
- **Human-in-the-Loop approval gate** (HITL)
- Strategy evolution and lesson learning
- **Feeds into →** Terminal/Coder Loop

🟠 **Terminal/Coder Loop (Right - ORANGE)**

- MetaGPT reads approved specs
- Executes terminal commands in Docker sandbox
- Writes code files visible in VNC editor
- Outputs to `/workspace` directory

⭐ **Safe Improvement Loop (Top - BLUE)**

- Monitors execution results across all loops
- Learns from successes and failures
- Informs both Research and Coder strategies
- Stores lessons in Neo4j knowledge graph

---

## Holistic Workstreams Overview (verified Nov 2025)

I have re-reviewed the codebase (graph integrations, strategy loop, executor hooks, curiosity services, UI/browser overlays, telemetry, and documentation) and confirmed the statements below accurately reflect the current implementation status. The backlog is organized into five coordinated workstreams that map detailed tasks to the remaining architectural gaps.

### 🧠 Workstream 1: Core Learning Loop

Focus: Manus’ “brain” and long-term memory.

- **Persistent Knowledge Graph (⏳ in progress)**: finalize Neo4j schemas for Strategy ↔ Lesson ↔ Action ↔ KnowledgeGap lifecycle, including timestamps and provenance.
- **Vector Memory Integration (🟡 partial)**: extend current hybrid retrieval so lessons and knowledge are embedded and retrievable via vector search.
- **CuriosityController Enhancements (🟢 baseline complete)**: controller, watchdog triggers, boredom checks, and GraphitiClient wrapper are implemented; expand passive detectors and automatic “Self-Reflection” task creation.
- **Gap Resolution Loop (🟡 partial)**: executor hooks create baseline strategies and gaps; need automated lesson synthesis jobs between runs and cross-session reinforcement logic.

### 👁️ Workstream 2: “Digital Eye” Overlay & Perception

Focus: richer browser awareness and interaction context.

- **Overlay Redesign (🟡 partial)**: existing Rango-style hints and screenshots are in place; add legend toggle, bounding-box states, and viewport indicators.
- **Enhanced Rendering (⏳ planned)**: device state markers (disabled/required/checked), modal layering cues, scroll prompts.
- **Deep DOM Inspection (⏳ planned)**: extend extraction helpers for comprehensive attribute capture, ensuring SERP parsing and DOM quotas are enforced automatically.

### 📊 Workstream 3: Learning Analytics & Feedback

Focus: observability, pattern detection, and feedback into planning.

- **Metrics Instrumentation (🟡 partial)**: research_metrics module emits telemetry; add strategy success/failure counters, gap resolution rates, and boredom statistics wiring to dashboards.
- **Dashboards & Reporting (⏳ planned)**: build visual/CLI surfaces for trend analysis and learning velocity.
- **Feedback Loop (⏳ planned)**: convert analytics into planning modifiers—e.g., promote top-performing strategies, flag gaps needing escalation.
- **Pattern Recognition (⏳ planned)**: analyze sequences of actions/strategies to recommend new baselines or retire obsolete ones.

### ⚙️ Workstream 4: Workflow & Tool Integration

Focus: end-to-end plumbing, research modalities, and external interfaces.

- **Backend Graphiti Integration (🟢 complete)**: async adapter and API wiring allow shared Neo4j access across curiosity, strategy, and telemetry.
- **Build Handoff (🟡 partial)**: MetaGPT wrapper/bridge exists; finalize requirements packaging, role assignment, and feedback flow back into lessons.
- **Research Workflow Completion (🟡 partial)**: web/data flows production-ready; deliver code-research path (API/doc exemplar mining) and enforce SERP/DOM quotas automatically.
- **Toolset Expansion (⏳ planned)**: integrate Chrome DevTools channel, Crawl4AI, and remaining MCP connectors (Memory MCP, custom servers).

### 🛡️ Workstream 5: Validation, Testing, & Documentation

Focus: reliability, guardrails, and authoritative references.

- **Schema Enforcement (🟢 foundation)**: CypherValidator enforces current relationships; extend it for future fields (timestamps, task linkage, ownership).
- **Automated Testing (🟢 foundation / 🟡 to expand)**: strategy resolver suite passes; broaden coverage to curiosity flows, overlay UI, and MetaGPT handoff contracts.
- **Guardrails & Evaluation (⏳ planned)**: create automated assessments for strategy upgrades/regressions, including offline replay tests.
- **Documentation & Guides (🟢 ongoing)**: this architecture doc, overlay usage guides, and workflow PRDs updated; continue producing executable examples and API references for new components.

## Reality vs Implementation (Research & Learning, Nov 2025)

- **Research endpoints (actual wiring)**
  - `/api/chat/research` (SSE) in `app/api/research_chat.py` now routes through `ManusEnhancedResearchAgent` plus MCP-based sequential thinking and stores research evidence in Graphiti via `get_graphiti().add_episode(...)`.
  - `/api/simple-research-chat` (POST) in `app/api/simple_research_chat.py` uses the enhanced `ResearchAgent` via `execute_research_query` for one-shot, non-streaming research reports.
- **Tool stack used during research**
  - Core tools: `BrowserUseTool`, `WebSearch`, `PythonExecute`, `StrReplaceEditor`, `AskHuman`, `Terminate`, `PlanningTool`.
  - These operate against a live, non-headless Chrome instance managed by `browser_service` (with Rango-style hints overlay), a shared Docker-backed terminal (xterm.js), and file editing via the editor tools.
- **Sequential thinking and research quotas**
  - Sequential thinking is fully wired via `SequentialThinkingIntegration` and the `sequential_thinking` MCP server; it is used by `ResearchAgent`, `ManusEnhancedResearchAgent`, `conversational_chat`, and the research SSE endpoint.
  - Research-oriented endpoints enforce structured exploration (SERP parsing, DOM capture, YouTube search, evidence quotas) before allowing final synthesis.
- **Neo4j/Graphiti learning loop (what exists vs what is wired)**
  - Graphiti integration is implemented and used: `app/api/graphiti_api.py` plus `app/memory/graphiti_integration.py` expose a shared Neo4j-backed knowledge graph, and research flows persist episodes directly into it.
  - Learning components (`CuriosityController`, `StrategyResolver`, `CuriosityIntegration`, `ExecutorIntegration`) implement the Task/Plan/Step/Action/Failure/Lesson/Strategy/KnowledgeGap patterns from `cypher_training_examples.json`, but executor hooks are not yet consistently invoked from all agent/flow execution paths, so the full lifecycle graph is **foundational but not yet saturated by every run**.

## Operational Execution Loops (validated Nov 2025)

Each interface surface runs as a closed-loop workflow with planning, execution, observation, and reflection stages. I rechecked the autonomous loop coordinator, `BrowserUseTool`, `ComputerUseTool`, sandbox adapters, and telemetry pipeline to ensure these descriptions align with the code.

### Building Agent Composite Loop

The building agent capability emerges from the integration of the computer system loop, code editor loop, and the vision feedback loop. Planning flows from `autonomous_loop.py` spawn workspace actions, terminal commands, and targeted edits that cooperate to implement and verify code changes end-to-end. The learning loop records the outcomes to evolve strategies.

### Research Loop (Browser + Vision + SERP + Rango Hints)

1. **Plan** – `autonomous_loop.py` orchestrates sequential thinking plans and delegates web subtasks (`planning_tool.py#L1-L627`).
   - `research_metrics` + SERP planner helpers enforce the default “top 5 results” exploration quota before actions are issued.
   - Planning artifacts persisted through `agent/discovery_research_agent.py` ensure research context continuity.
2. **Act** – `tool/browser_use_tool.py` issues navigation, DOM extraction, and hint-selection commands to BrowserService.
   - Rango overlay renderer labels interactive elements and streams metadata (`rango_hints`) back to the conversation state.
   - SERP handler (`search/serp_parser.py`) auto-expands result tiles, while exploration tracker reminds the agent to capture alternate links.
3. **Observe** – `browser_use_tool.py` + telemetry capture annotated screenshots; qwen3-vl processing runs in `app/api/graphiti_api.py` vision helpers for multimodal summaries.
   - DOM capture manager enforces automatic extraction (`browser_use_tool.py`, `crawl4ai.py`) with 500 KB text guardrails.
   - Structured hints and overlays are logged for downstream tool selection.
4. **Reflect** – Execution results feed into `curiosity_controller.py`, SERP coverage metrics, and hybrid memory caches, enabling follow-up strategy adjustments recorded in Neo4j.

### Computer System (Terminal + Filesystem + Code Editor) Loop

1. **Plan** – PlanningTool surfaces command intents which flow into `agent/autonomous_loop.py` action queue.
2. **Execute** – `tool/bash.py`, `tool/python_execute.py`, and `tool/computer_use_tool.py` proxy commands into the sandbox; stdout streams back to the UI terminal panel in real time via **shared bash session**.
3. **Observe** – `research_metrics` telemetry logs command output, exit codes, and duration for later analysis.
4. **Reflect** – Planner and curiosity modules tag failed commands; persistent gaps route into the learning loop for strategy updates.

**Terminal System Implementation (Nov 2025 Update)**:
- **Shared Interactive Bash**: User and agent commands execute in the SAME bash session via `global_terminal_socket`, ensuring shared state (environment variables, working directory, process state).
- **Persistent Workspace**: All operations occur in `/workspace` (Docker volume `manus-workspace`), persisting across container restarts and accessible from host at `/var/lib/docker/volumes/manus-workspace/_data`.
- **WebSocket Terminal**: `TerminalTab.jsx` connects to `/api/terminal-ws` endpoint, rendering a Kali Linux-style prompt with automatic venv/conda detection.
- **Race Condition Prevention**: `terminal_command_lock` mutex prevents concurrent writes when user types while agent executes.
- **Export API**: `GET /api/export-workspace` generates .zip of workspace, excluding sensitive files (constitution.md, .env, .git, node_modules).

### Code Editor Loop (Building Agent Component)

1. **Plan** – Strategies from Neo4j and task plans in `executor_integration.py` decide code changes.
2. **Apply** – `tool/str_replace_editor.py`, `tool/file_operators.py`, and sandbox adapters write edits; visual diffs surface through the UI editor.
3. **Validate** – Terminal loop triggers `pytest`/linters; results enter strategy metrics (`curiosity_metrics.py`).
4. **Record** – Successful patches are linked to Task/Strategy nodes via `strategy_resolver.py` recording hooks; failures spawn Lessons and KnowledgeGaps.

> **Building Agent**: The terminal and editor loops jointly deliver implementation capabilities—planning flows feed commands to the sandbox while editor tools apply code updates, forming the complete build automation surface.

### Vision Feedback Loop

1. **Capture** – Browser service auto-saves viewport screenshots with overlay metadata.
2. **Interpret** – qwen3-vl processes images; range hints and DOM snippets provide multimodal context.
3. **Decide** – Observations inform research and code loops, prompting adjustments or verifications.
4. **Store** – Relevant visual insights are written into session memory and surfaced to the curiosity controller when inconsistencies arise.

### Learning Loop (Cross-cutting, Graphiti-backed)

1. **Detect** – `curiosity_controller.py` evaluates boredom, gaps, and dissonance signals, invoking StrategyResolver when thresholds are crossed.
2. **Resolve** – The controller spins up research/terminal/editor actions to address gaps; GraphitiClient (`memory/graphiti_integration.py`) runs async Cypher to fetch supporting context.
3. **Synthesize** – `strategy_resolver.py` converts Failures into Lessons and evolves Strategies; `knowledge` nodes are created when gaps close.
4. **Reinforce** – Neo4j Aura stores updated graph state while vector embeddings (Qdrant) aid retrieval; roadmap notes anticipate distilling long-term knowledge back into model fine-tuning.

## Persistent Knowledge Graph Blueprint (verified Nov 2025)
## The Relay Race Architecture: Human-Approved Handoff Pattern (verified Nov 2025)

The complete system implements a **Relay Race** pattern where autonomous agents pass a "baton" through a human approval gate before execution. This architecture eliminates hallucination risk through file-based truth grounding and explicit human-in-the-loop (HITL) validation.

### The Three Runners

**Runner 1: Research Loop (Data Gathering)**
- **Agent**: `ManusEnhancedResearchAgent` + `DataAnalystAgent`
- **Endpoint**: `/api/research/with_analysis` (SSE streaming)
- **File**: `app/api/research_with_analyst.py`
- **Output**: 5 markdown specification files (the "baton")
- **Storage**: Docker volume at `/workspace/session_{session_id}/`

**The Handoff Zone: Human-in-the-Loop Approval**
- **UI Component**: `ApprovalModal.jsx` (5 individual file buttons)
- **File**: `manus_ui_frontend/src/components/ApprovalModal.jsx`
- **User Actions**: View, edit, approve, or reject specs
- **Critical Feature**: Constitution.md contains secrets (WiFi credentials, API keys) - user must validate

**Runner 2: Implementation Loop (Code Building)**
- **Agent**: MetaGPT `Engineer2` with constitution injection
- **Endpoint**: `/api/execute-specs` (SSE streaming)
- **File**: `app/api/spec_execution_api.py`
- **Wrapper**: `metagpt_openmanus_wrapper.py`
- **Execution**: Reads specs from disk, injects constitution into system prompt, builds code

### The Baton: Five Specification Files

Written to: `/workspace/session_{session_id}/`
- `constitution.md` - Project principles, secrets, guardrails
- `spec.md` - Feature specifications and user stories
- `plan.md` - Technical implementation plan
- `tasks.md` - Actionable task breakdown
- `research.md` - Research findings and evidence

### Exact Implementation: The Handoff Code

**Step 1: Research Agent Writes Specs to Disk**
```python
# File: app/api/research_with_analyst.py:355-370
workspace_dir = Path("/workspace")
session_dir = workspace_dir / f"session_{session_id}"
session_dir.mkdir(parents=True, exist_ok=True)

for file_name, content in spec_files.items():
    file_path = session_dir / f"{file_name}.md"
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)  # WRITES TO DISK (Source of Truth)
```

**Step 2: User Clicks Build - Handoff Triggered**
```typescript
// File: useOpenManus.ts:427-437
const response = await fetch('/api/execute-specs', {
  method: 'POST',
  body: JSON.stringify({
    session_id: state.sessionId,  // Links Loop1 to Loop2
    constitution_md: state.editedSpec.constitution_md,
    spec_md: state.editedSpec.spec_md,
    plan_md: state.editedSpec.plan_md,
    tasks_md: state.editedSpec.tasks_md
  })
});
```

**Step 3: MetaGPT Wrapper Injects Constitution**
```python
# File: metagpt_openmanus_wrapper.py:561-592
engineer_system_prompt = f"""You are an expert software engineer.

# PROJECT CONSTITUTION (MUST FOLLOW)
{constitution}

# APPROVED SPECIFICATIONS
{spec}
"""
ctx.system_prompt = engineer_system_prompt
engineer = Engineer2(context=ctx)
```

### Critical Architecture Principles

**1. Controller-Renderer Decoupling (Anti-Hallucination)**
- **LLM Role**: Decide WHAT to do (logic, planning)
- **Backend Role**: Execute actions on disk (source of truth)
- **Frontend Role**: Read and display reality (from disk)
- **Result**: UI can never show hallucinated code because it only reads from filesystem

**2. File-Based Truth Grounding**
```
User asks: "Show me server.py"
UI fetches: GET /api/fs/read?path=/workspace/session_123/server.py
Backend reads: Actual bytes from Docker volume
Monaco displays: REAL file content (not LLM memory)
```

**3. Router Registration (Critical for Handoff)**
```python
# File: app/api_server.py:71-73
from app.api.research_with_analyst import router as research_analyst_router
app.include_router(research_analyst_router, tags=["research-analyst"])

# File: app/api_server.py:110-112
from app.api.spec_execution_api import router as spec_execution_router
app.include_router(spec_execution_router, tags=["spec-execution"])
```


I cross-checked this schema against the current StrategyResolver, Graphiti integration, curiosity services, and CypherValidator to ensure the tables below match the implemented and planned graph model.

### Node Label Specifications

| Label | Properties (and Data Types) | Description |
| --- | --- | --- |
| 🤖 Agent | **name**: string | The AI agent itself (e.g., “Janus”). |
| 👤 User | **name**: string | Human operators or users (e.g., “thedoc”). |
| 🛠️ Tool | **name**: string, description: string | The agent’s anatomy — a distinct tool it can use (e.g., “BrowserTool”). |
| ⚡ Ability | **name**: string, description: string | A specific function a tool provides (e.g., “browser.click”). |
| 🎯 Task | **name**: string, status: string, startTime: datetime, endTime: datetime | A high-level goal or objective. Status ∈ {Pending, InProgress, Completed, Failed}. |
| 🗺️ Plan | **name**: string, status: string | A sequence of steps to achieve a task (Status ∈ {Pending, InProgress, Completed, Failed}). |
| 👟 Step | **action**: string, sequence: int, status: string | A single action within a plan. Status ∈ {Pending, InProgress, Completed, Failed}. |
| 🏃 Action | name: string, params: map, timestamp: datetime | An executed instance of an ability (e.g., name: "browser.click"). |
| 💥 Failure | reason: string, timestamp: datetime, significance: string, emotional_context: string | A recorded failed action. |
| 💡 Lesson | **name**: string, timestamp_learned: datetime | A synthesized piece of wisdom from a failure. |
| 🧭 Strategy | **name**: string, priority: int, timestamp_created: datetime | An actionable playbook entry derived from a lesson. |
| ❓ KnowledgeGap | **topic**: string, status: string, source_drive: string, timestamp_discovered: datetime | A unique question the agent has (Status ∈ {Pending, Under Investigation, Resolved}). |
| 📚 Knowledge | **topic**: string, content: string, source: string, timestamp: datetime | A learned fact answering a knowledge gap. |
| 😵 CognitiveDissonance | timestamp: datetime | A conflict event between expectation and reality. |
| 💭 Expectation | value: string, timestamp: datetime | The agent’s prediction of what should happen. |
| 🙈 Observation | value: string, timestamp: datetime | The agent’s record of what actually happened. |
| 🎢 Drive | **name**: string | A core motivation (e.g., “Curiosity”, “Boredom”). |

### Relationship Type Specifications

| Type | Start Node(s) | End Node(s) | Properties | Description |
| --- | --- | --- | --- | --- |
| HAS_ABILITY | Tool | Ability |  | A tool has this ability. |
| USES_TOOL | Agent | Tool |  | The agent can use this tool. |
| HAS_OBLIGATION | Agent | User | description: string | The agent’s core purpose for a user. |
| PART_OF_TASK | Action, Failure | Task |  | Event occurred during this task. |
| HAS_PLAN | Task | Plan |  | Task is executed by this plan. |
| HAS_STEP | Plan | Step |  | Plan is composed of this step. |
| CURRENT_STEP | Plan | Step |  | The active step in the plan. |
| EXECUTED_BY | Action | Tool |  | Action was performed by this tool. |
| EXECUTED_STEP | Action | Step |  | Action attempted to complete this step. |
| FAILED_STEP | Failure | Step |  | Step that failed. |
| USED_STRATEGY | Action | Strategy |  | Action was guided by this strategy. |
| CAUSED_BY | Failure | Action |  | Failure was the result of this action. |
| LEARNED_FROM | Lesson | Failure |  | Lesson synthesized from this failure. |
| INFORMED_BY | Strategy | Lesson |  | Strategy created because of this lesson. |
| OVERRIDES | Strategy | Strategy | reason: string | New strategy replaces the old one. |
| APPLIES_TO | Strategy | Ability |  | Strategy is a “how-to” for this ability. |
| DISCOVERED_DURING | KnowledgeGap | Task |  | Gap identified during this task. |
| NEEDS_INVESTIGATION | Strategy | KnowledgeGap |  | Fallback strategy depends on resolving this gap. |
| INVESTIGATES | Action | KnowledgeGap |  | Action attempts to resolve this gap. |
| FILLS_GAP | Knowledge | KnowledgeGap |  | Knowledge answers this gap. |
| LED_TO_KNOWLEDGE | Action | Knowledge |  | Action produced the knowledge. |
| CONFLICTS | CognitiveDissonance | Expectation, Observation |  | Links the conflicting pair. |
| TRIGGERS | Drive | Action |  | Drive triggered this action. |

## Layered Architecture Suite

- Final Corrected Implementation

```mermaid
flowchart TD
    %% ==================== USER INTERFACE LAYER ====================
    subgraph UI ["🎀 User Interface Layer - ✅ IMPLEMENTED"]
        UI1["ChatView.jsx<br/>React Chat Interface ✅"]
        UI2["PromptInput.jsx<br/>Message Input Component ✅"]
        UI3["MessageList.jsx<br/>Chat History Display ✅"]
        UI4["ApprovalModal.jsx<br/>Human-in-the-Loop ✅"]
        UI5["BrowserTab.jsx<br/>Browser View Panel ✅"]
        UI6["TerminalTab.jsx<br/>Terminal Access ✅"]
        UI7["ChatModeSwitcher.jsx<br/>Mode Selection ✅"]
        
        UI1 --> UI2
        UI2 --> UI3
        UI3 --> UI4
        UI3 --> UI5
        UI3 --> UI6
        UI1 --> UI7
    end
    
    %% ==================== API GATEWAY LAYER ====================
    subgraph API ["🔴 API Gateway Layer - ✅ IMPLEMENTED"]
        API1["api_server.py<br/>Main FastAPI Server ✅"]
        API2["simple_research_chat.py<br/>Enhanced Research Endpoint ✅"]
        API3["research_chat.py<br/>SSE Research Stream ✅"]
        API4["browser_proxy.py<br/>Browser API Proxy ✅"]
        API5["browser_use_api.py<br/>Browser Tool API ✅"]
        API6["browser_state.py<br/>Browser State Management ✅"]
        API7["system_prompt.py<br/>Dynamic Prompt System ✅"]
        API9["chat_router.py<br/>Chat Endpoint Router ✅"]
        API10["terminal_api.py<br/>Terminal Operations ✅"]
        API11["code_api.py<br/>Code Execution API ✅"]
        API12["visual_grounding.py<br/>Screenshot Analysis ✅"]
        API13["web_chromedev_tools.py<br/>DevTools Integration ⚪"]
        API14["browser_session_manager.py<br/>Session Management ✅"]
        API15["browser_memory_neo4j.py<br/>Browser Memory ⚪"]
        
        API1 --> API2
        API1 --> API3
        API1 --> API4
        API1 --> API5
        API1 --> API6
        API1 --> API7
        API1 --> API9
        API1 --> API10
        API1 --> API11
        API1 --> API12
        API1 --> API13
        API1 --> API14
        API1 --> API15
    end
    
    %% ==================== AGENT ORCHESTRATION LAYER ====================
    subgraph AGENTS ["🔵 Agent Orchestration Layer - ✅ IMPLEMENTED"]
        subgraph RESEARCH ["Enhanced Research Agents - ✅ IMPLEMENTED"]
            RA1["research_agent.py<br/>Comprehensive Research Handler ✅"]
            RA2["manus.py<br/>General Purpose Agent ✅"]
            RA3["sequential_thinking_integration.py<br/>MCP Thinking Process ✅"]
        end
        
        subgraph SPECIALIZED ["Specialized Agents - ✅ IMPLEMENTED"]
            SA1["browser.py<br/>Browser Automation Agent ✅"]
            SA2["data_analysis.py<br/>Data Analysis Specialist ✅"]
            SA3["sandbox_agent.py<br/>Sandbox Execution Agent ✅"]
            SA4["mcp_agent.py<br/>MCP Integration Agent ✅"]
            SA5["react_agent.py<br/>ReAct Reasoning Agent ⚪"]
            SA6["swe_agent<br/>Software Engineering Agent ⚪"]
        end
        
        subgraph METAGPT ["MetaGPT Team Coordination - 🔄 PARTIALLY IMPLEMENTED"]
            MG1["software_company.py<br/>Team Orchestrator ✅"]
            MG2["team.py<br/>Team Management ✅"]
            MG3["roles/ PM, Architect, Engineer<br/>Specialized Role Agents ✅"]
            MG4["metagpt_openmanus_wrapper.py<br/>Wrapper Integration ✅"]
            MG5["metagpt_tool_bridge.py<br/>Tool Bridging ✅"]
        end
        
        RA1 --> RA2
        RA1 --> RA3
        RA1 --> SA1
        RA1 --> SA2
        RA1 --> SA3
        RA1 --> SA4
        RA1 --> SA5
        RA1 --> SA6
        RA1 --> MG1
        MG1 --> MG2
        MG2 --> MG3
        MG2 --> MG4
        MG4 --> MG5
    end
    
    %% ==================== BROWSER AUTOMATION LAYER ====================
    subgraph BROWSER ["🟠 Browser Automation Layer - ✅ IMPLEMENTED"]
        subgraph BROWSER_CORE ["Browser Core Services - ✅ IMPLEMENTED"]
            BC1["browser_service.py<br/>Browser Manager Service ✅"]
            BC2["BrowserUseTool<br/>Playwright + Chromium Bridge ✅"]
            BC3["BrowserContextHelper<br/>State Management ✅"]
            BC4["load_browser_use_tools.py<br/>Tool Loading ✅"]
        end
        
        subgraph BROWSER_PROXY ["Browser Proxy & State - ✅ IMPLEMENTED"]
            BP1["Browser State Stream<br/>Real-time State Updates ✅"]
            BP2["VNC WebSocket Proxy<br/>Visual Browser Interface ✅"]
            BP3["Chrome DevTools Protocol<br/>Low-level Browser Control ⚪"]
            BP4["Screenshot Manager<br/>Visual Analysis Service ✅"]
            BP5["Browser Session Manager<br/>Session Persistence ✅"]
        end
        
        subgraph BROWSER_TOOLS ["Browser Tools - ✅ IMPLEMENTED"]
            BT1["Web Search<br/>Multi-engine Search ✅"]
            BT2["Crawl4AI<br/>Content Extraction ⚪"]
            BT3["Element Interaction<br/>Click, Type, Scroll ✅"]
            BT4["Form Automation<br/>Form Filling & Submission ✅"]
            BT5["Tab Management<br/>Multi-tab Operations ✅"]
            BT6["JavaScript Execution<br/>Custom JS Runner ✅"]
        end
        
        BC1 --> BC2
        BC2 --> BC3
        BC3 --> BC4
        BC1 --> BP1
        BP1 --> BP2
        BP1 --> BP3
        BP1 --> BP4
        BP1 --> BP5
        BC2 --> BT1
        BC2 --> BT2
        BC2 --> BT3
        BC2 --> BT4
        BC2 --> BT5
        BC2 --> BT6
    end
    
    %% ==================== TOOL ECOSYSTEM ====================
    subgraph TOOLS ["🟤 Tool Ecosystem - ✅ IMPLEMENTED"]
        subgraph CORE_TOOLS ["Core Tool Collection - ✅ IMPLEMENTED"]
            CT1["PythonExecute<br/>Code Execution Engine ✅"]
            CT2["StrReplaceEditor<br/>File Operations ✅"]
            CT3["AskHuman<br/>Human Interaction ✅"]
            CT4["Terminate<br/>Process Control ✅"]
            CT5["BashTool<br/>Terminal Commands ✅"]
        end
        
        subgraph SPECIALIZED_TOOLS ["Specialized Tools - ✅ IMPLEMENTED"]
            ST1["BrowserUseTool<br/>Browser Automation ✅"]
            ST2["WebSearch<br/>Search Engine Integration ✅"]
            ST3["MCPClientTool<br/>External MCP Servers ✅"]
            ST4["ChartVisualization<br/>Data Visualization ✅"]
            ST5["CodeAnalysis<br/>Static Code Analysis ⚪"]
            ST6["VisualGrounding<br/>Image Understanding ✅"]
            ST7["PlanningTool<br/>Research Strategy Management ✅"]
        end
        
        subgraph MCP_TOOLS ["MCP Integration Tools - 🔄 PARTIALLY IMPLEMENTED"]
            MT1["Sequential Thinking MCP<br/>External Reasoning 🔄"]
            MT2["Memory MCP<br/>External Memory Systems ⚪"]
            MT3["Custom MCP Servers<br/>Third-party Integrations 🔄"]
        end
        
        CT1 --> CT2
        CT2 --> CT3
        CT3 --> CT4
        CT1 --> CT5
        CT1 --> ST1
        ST1 --> ST2
        ST2 --> ST3
        ST3 --> ST4
        ST4 --> ST5
        ST4 --> ST6
        ST4 --> ST7
        CT3 --> MT1
        MT1 --> MT2
        MT2 --> MT3
    end
    
    %% ==================== MEMORY & KNOWLEDGE SYSTEMS ====================
    subgraph MEMORY ["⚫ Memory & Knowledge Systems - 🔄 PARTIALLY IMPLEMENTED"]
        subgraph PERSISTENT ["Persistent Memory - 🔄 PARTIALLY IMPLEMENTED"]
            PM1["Neo4j Browser Memory<br/>Graph Database Storage ⚪"]
            PM2["Qdrant Vector Store<br/>Tool Recommendation Index ⚪"]
            PM3["Lessons Memory<br/>Learned Patterns 🔄"]
            PM4["Tool Catalog<br/>Static Tool Reference ✅"]
            PM5["Experience Pool<br/>MetaGPT Learning ✅"]
        end
        
        subgraph SESSION ["Session Memory - ✅ IMPLEMENTED"]
            SM1["Research Session Data<br/>Current Research Context ✅"]
            SM2["Browser State Memory<br/>Current Page State ✅"]
            SM3["Tool Performance Metrics<br/>Usage Analytics ✅"]
            SM4["Conversation History<br/>Chat Session Data ✅"]
        end
        
        subgraph LEARNING ["Learning Systems - 🔄 PARTIALLY IMPLEMENTED"]
            LS1["Pattern Recognition<br/>Research Method Optimization 🔄"]
            LS2["Tool Selection Learning<br/>Automated Tool Choice 🔄"]
            LS3["Success Rate Tracking<br/>Performance Analytics 🔄"]
            LS4["Cross-session Learning<br/>Knowledge Transfer 🔄"]
        end
        
        PM1 --> PM2
        PM2 --> PM3
        PM3 --> PM4
        PM4 --> PM5
        SM1 --> SM2
        SM2 --> SM3
        SM3 --> SM4
        LS1 --> LS2
        LS2 --> LS3
        LS3 --> LS4
    end
    
    %% ==================== PLANNING & REASONING ====================
    subgraph REASONING ["🧠 Planning & Reasoning - ✅ IMPLEMENTED"]
        subgraph SEQUENTIAL ["Sequential Thinking - ✅ IMPLEMENTED"]
            SEQ1["Multi-step Reasoning<br/>Complex Problem Solving ✅"]
            SEQ2["Plan Decomposition<br/>Task Breakdown ✅"]
            SEQ3["Step Validation<br/>Progress Checking ✅"]
            SEQ4["Adaptive Planning<br/>Dynamic Strategy Adjustment ✅"]
        end
        
        subgraph STRATEGY ["Strategic Planning - ✅ IMPLEMENTED"]
            STR1["Research Methodology<br/>Systematic Approach ✅"]
            STR2["Tool Selection Strategy<br/>Optimal Tool Choice ✅"]
            STR3["Resource Allocation<br/>Computational Planning ✅"]
            STR4["Quality Assurance<br/>Result Validation ✅"]
        end
        
        subgraph DECISION ["Decision Making - ✅ IMPLEMENTED"]
            DEC1["Research Type Detection<br/>Automatic Classification ✅"]
            DEC2["Handoff Decision Point<br/>Build/Research Split ✅"]
            DEC3["Tool Effectiveness Analysis<br/>Performance Evaluation ✅"]
            DEC4["Learning Opportunity Detection<br/>Knowledge Capture ✅"]
        end
        
        SEQ1 --> SEQ2
        SEQ2 --> SEQ3
        SEQ3 --> SEQ4
        STR1 --> STR2
        STR2 --> STR3
        STR3 --> STR4
        DEC1 --> DEC2
        DEC2 --> DEC3
        DEC3 --> DEC4
    end
    
    %% ==================== RESEARCH WORKFLOWS ====================
    subgraph WORKFLOWS ["🔵 Research Workflows - ✅ IMPLEMENTED"]
        subgraph WEB_RESEARCH ["Web Research Workflow - ✅ IMPLEMENTED"]
            WR1["Search Strategy<br/>Multi-engine Approach ✅"]
            WR2["Content Extraction<br/>Structured Data Harvest ✅"]
            WR3["Visual Analysis<br/>Screenshot Understanding ✅"]
            WR4["Source Validation<br/>Credibility Assessment ✅"]
        end
        
        subgraph CODE_RESEARCH ["Code Research Workflow - 🔄 PARTIALLY IMPLEMENTED"]
            CR1["Documentation Analysis<br/>API Research 🔄"]
            CR2["Example Extraction<br/>Usage Patterns 🔄"]
            CR3["Best Practices Identification<br/>Quality Standards 🔄"]
            CR4["Implementation Planning<br/>Development Strategy 🔄"]
        end
        
        subgraph DATA_RESEARCH ["Data Research Workflow - ✅ IMPLEMENTED"]
            DR1["Data Source Discovery<br/>Information Gathering ✅"]
            DR2["Statistical Analysis<br/>Pattern Recognition ✅"]
            DR3["Visualization Creation<br/>Insight Presentation ✅"]
            DR4["Hypothesis Generation<br/>Research Questions ✅"]
        end
        
        subgraph BUILD_HANDOFF ["Build Handoff Workflow - 🔄 PARTIALLY IMPLEMENTED"]
            BH1["Requirements Compilation<br/>Research Summary 🔄"]
            BH2["Technical Specifications<br/>Implementation Details 🔄"]
            BH3["MetaGPT Team Assembly<br/>Role Assignment 🔄"]
            BH4["Progress Monitoring<br/>Build Tracking 🔄"]
        end
        
        WR1 --> WR2
        WR2 --> WR3
        WR3 --> WR4
        CR1 --> CR2
        CR2 --> CR3
        CR3 --> CR4
        DR1 --> DR2
        DR2 --> DR3
        DR3 --> DR4
        BH1 --> BH2
        BH2 --> BH3
        BH3 --> BH4
    end
    
    %% ==================== CONFIGURATION & SETTINGS ====================
    subgraph CONFIG ["⚙️ Configuration & Settings - ✅ IMPLEMENTED"]
        CFG1["config/config2.yaml<br/>Main Configuration ✅"]
        CFG2["config_mirror.py<br/>Configuration Synchronization ✅"]
        CFG3["metagpt/configs/<br/>MetaGPT Settings ✅"]
        CFG4[".env Environment<br/>Environment Variables ✅"]
        CFG5["vault.example.yaml<br/>Security Configuration ✅"]
        
        CFG1 --> CFG2
        CFG2 --> CFG3
        CFG3 --> CFG4
        CFG4 --> CFG5
    end
    
    %% ==================== EXTERNAL INTEGRATIONS ====================
    subgraph EXTERNAL ["🌐 External Integrations - ✅ IMPLEMENTED"]
        EXT1["OpenAI GPT Models<br/>LLM Services ✅"]
        EXT2["Qwen3-VL Vision<br/>Image Understanding ✅"]
        EXT3["Nomic Embeddings<br/>Vector Representations ✅"]
        EXT4["DeepSeek Models<br/>Reasoning Services ✅"]
        EXT5["Docker Services<br/>Containerized Components ✅"]
        EXT6["Neo4j Database<br/>Graph Database ⚪"]
        EXT7["Qdrant Vector DB<br/>Vector Storage ⚪"]
        
        EXT1 --> EXT2
        EXT2 --> EXT3
        EXT3 --> EXT4
        EXT4 --> EXT5
        EXT5 --> EXT6
        EXT6 --> EXT7
    end
    
    %% ==================== MAIN FLOW CONNECTIONS ====================
    
    %% UI to API Flow
    UI1 --> API1
    UI2 --> API2
    UI3 --> API3
    UI5 --> API5
    UI6 --> API10
    
    %% API to Agent Flow
    API2 --> RA1
    API3 --> RA1
    API4 --> SA1
    API5 --> SA1
    
    %% Agent to Browser Flow
    RA1 --> BC1
    SA1 --> BC1
    MG1 --> BC1
    
    %% Agent to Tool Flow
    RA1 --> CT1
    RA1 --> CT2
    RA1 --> CT3
    RA1 --> CT4
    RA1 --> CT5
    RA1 --> ST1
    RA1 --> ST2
    RA1 --> ST3
    RA1 --> ST4
    RA1 --> ST5
    RA1 --> ST6
    RA1 --> ST7
    
    %% Agent to Memory Flow
    RA1 --> PM1
    RA1 --> PM2
    RA1 --> PM3
    RA1 --> PM4
    RA1 --> PM5
    RA1 --> SM1
    RA1 --> SM2
    RA1 --> SM3
    RA1 --> SM4
    
    %% Agent to Reasoning Flow
    RA1 --> SEQ1
    RA1 --> STR1
    RA1 --> DEC1
    
    %% Workflow Orchestration
    RA1 --> WR1
    RA1 --> CR1
    RA1 --> DR1
    RA1 --> BH1
    
    %% Learning Loop
    DEC4 --> LS1
    LS1 --> LS2
    LS2 --> LS3
    LS3 --> LS4
    LS4 --> PM3
    LS4 --> SM3
    
    %% Build Handoff
    BH4 --> MG1
    MG1 --> MG2
    MG2 --> MG3
    
    %% Configuration Dependencies
    CFG1 --> API1
    CFG2 --> API1
    CFG3 --> MG1
    CFG4 --> API1
    CFG5 --> API1
    
    %% External Service Dependencies
    EXT1 --> API1
    EXT2 --> API12
    EXT3 --> PM2
    EXT4 --> API1
    EXT5 --> API1
    EXT6 --> PM1
    EXT7 --> PM2
    
    %% ==================== IMPLEMENTATION STATUS LEGEND ====================
    classDef implemented fill:#90EE90,stroke:#32CD32,stroke-width:2px
    classDef partial fill:#FFD700,stroke:#FF8C00,stroke-width:2px
    classDef planned fill:#FFB6C1,stroke:#FF69B4,stroke-width:2px
    
    %% Apply Classifications
    class UI,UI1,UI2,UI3,UI4,UI5,UI6,UI7 implemented
    class API,API1,API2,API3,API4,API5,API6,API7,API9,API10,API11,API12,API14 implemented
    class API13,API15 partial
    class AGENTS,RA1,RA2,RA3,SA1,SA2,SA3,SA4,MG1,MG2,MG3,MG4,MG5 implemented
    class SA5,SA6 partial
    class BROWSER,BC1,BC2,BC3,BC4,BP1,BP2,BP4,BP5,BT1,BT3,BT4,BT5,BT6 implemented
    class BP3,BT2 partial
    class TOOLS,CT1,CT2,CT3,CT4,CT5,ST1,ST2,ST3,ST4,ST6,ST7 implemented
    class ST5,MT1,MT3 partial
    class MT2,PM1,PM2,LS1,LS2,LS3,LS4 partial
    class PM3,PM4,PM5,SM1,SM2,SM3,SM4 implemented
    class REASONING,SEQ1,SEQ2,SEQ3,SEQ4,STR1,STR2,STR3,STR4,DEC1,DEC2,DEC3,DEC4 implemented
    class WORKFLOWS,WR1,WR2,WR3,WR4,DR1,DR2,DR3,DR4 implemented
    class CR1,CR2,CR3,CR4,BH1,BH2,BH3,BH4 partial
    class CONFIG,CFG1,CFG2,CFG3,CFG4,CFG5 implemented
    class EXTERNAL,EXT1,EXT2,EXT3,EXT4,EXT5 implemented
    class EXT6,EXT7 partial
- **Memory Systems** with both session and persistent storage
- **Complete Tool Ecosystem** including the new PlanningTool, expanded below

The implementation status is now clearly marked and aligned with the actual codebase, providing an accurate view of what has been built versus what remains to be implemented.

### Tool Catalog (current as of Nov 2025)

| Category | Status | Tools |
| --- | --- | --- |
| Core execution & editing | ✅ Implemented | `PythonExecute`, `BashTool`, `StrReplaceEditor`, `FileOperators`, `CreateChatCompletion`, `Terminate` |
| Human & sandbox interaction | ✅ Implemented | `AskHuman`, `ComputerUseTool`, sandbox toolset (`sandbox/` helpers) |
| Browser & web intelligence | ✅ Implemented | `BrowserUseTool`, `WebSearch`, search helpers (`search/`), `planning_tool` browser actions |
| Planning & reasoning | ✅ Implemented | `PlanningTool`, `planning` primitives, `ToolCollection` orchestration |
| Visualization & reporting | ✅ Implemented | `ChartVisualization` suite |
| MCP connectivity | ✅ Implemented / 🔄 Expanding | `MCPClientTool`, `mcp` utilities (Memory MCP still planned) |
| Data extraction | 🔄 In progress | `Crawl4AI` adapter (planned Chrome DevTools integration) |

> Verification notes: Directories under `app/tool/` were inspected to confirm each tool’s availability and purpose. Planned items (e.g., Memory MCP, Chrome DevTools, Crawl4AI enhancements) remain on the roadmap within Workstream 4.

## Terminal & Workspace System (Nov 17 2025 Implementation)

The terminal system provides a shared, persistent execution environment where both user and AI agent interact with the same bash session, ensuring true state sharing and file persistence.

### Architecture

**WebSocket Terminal (`/api/terminal-ws`)**:
- Frontend: `TerminalTab.jsx` renders xterm.js terminal with full ANSI color support
- Backend: `terminal_websocket_endpoint()` in `api_server.py` manages WebSocket connections
- Container: Executes interactive bash in `manus-sandbox` Docker container

**Shared Bash Session**:
- Single `global_terminal_socket` shared between all clients and the agent
- User keystrokes and agent commands go to the SAME bash process
- Environment variables, working directory, and process state fully shared
- `terminal_command_lock` mutex prevents race conditions during concurrent writes

**Persistent Workspace**:
- Docker volume: `manus-workspace` mounted at `/workspace` in container
- Host path: `/var/lib/docker/volumes/manus-workspace/_data`
- All agent-created files persist across container restarts
- Accessible for direct host inspection and backup

### Terminal Prompt

**Kali Linux-Style Multi-line Prompt**:
```bash
┌──(manus㉿terminal)-[/workspace]
└─$ 
```

**Auto-detection**:
- Python venv: `(myenv) ┌──(manus㉿terminal)-[/workspace/project]`
- Conda: `(base) ┌──(manus㉿terminal)-[/workspace]`
- Detects `$VIRTUAL_ENV` and `$CONDA_DEFAULT_ENV` environment variables

**Implementation** (Lines 1656-1661 in `api_server.py`):
- Startup script `/tmp/terminal_start.sh` created dynamically
- Sets `TERM=xterm-256color` for full color support
- Custom PS1 with ANSI escape codes for green/blue colors

### Agent Terminal Integration

**Function**: `run_in_shared_terminal(command: str)` (Lines 313-348)

**How It Works**:
1. Acquires `terminal_command_lock` mutex
2. Sends `command + "\n"` to `global_terminal_socket`
3. Output automatically broadcasts via `pipe_docker_to_ws()`
4. No separate exec_run—uses the same interactive bash as user

**Benefits**:
- Agent `cd /workspace/project` → User sees changed directory
- User `export VAR=value` → Agent can use the variable
- Shared command history and shell state

### Workspace Export API

**Endpoint**: `GET /api/export-workspace` (Lines 1747-1806)

**Functionality**:
- Zips `/var/lib/docker/volumes/manus-workspace/_data` from host
- Returns `workspace.zip` as downloadable file
- Automatically excludes sensitive files:
  - `constitution.md` (contains sensitive data)
  - `.env`, `.env.local`, `.env.production`
  - `.git`, `__pycache__`, `node_modules`
  - `.DS_Store`, `Thumbs.db`

**Usage**:
```bash
curl http://localhost:8002/api/export-workspace -o workspace.zip
```

### File Persistence

**Write Function**: `write_file_to_container(file_path, content)` (Lines 351-367)
- Changed from `/app/` to `/workspace/` for persistence
- Uses Docker's `put_archive` API for atomic file writes
- All agent-created files survive container restarts

**Tool Integration**:
- `BashTool` executes commands in shared bash (`/workspace` as cwd)
- `StrReplaceEditor` and `FileOperators` write to `/workspace`
- `PythonExecute` runs scripts with access to persistent files

### Container Tools

**Pre-installed in `manus-sandbox`**:
- Python 3.12.12 + pip
- Node.js v20.19.2 + npm 9.2.0
- git 2.47.3
- gcc/g++/make
- vim, nano, htop, tree
- curl, wget, unzip

**Python Packages**:
- Web: Flask, FastAPI, uvicorn, requests
- Data: pandas, numpy, beautifulsoup4
- AI: langchain, openai, anthropic, browser-use, playwright
- DB: SQLAlchemy, psycopg2-binary

### Technical Details

**WebSocket Flow**:
1. Client connects → `active_terminal_sockets.add(websocket)`
2. First connection spawns bash in container
3. `pipe_docker_to_ws()` reads stdout/stderr, broadcasts to all sockets
4. User input → `global_terminal_socket._sock.send()`
5. Agent commands → same socket via `run_in_shared_terminal()`

**State Management**:
- `global_terminal_container`: Docker container reference
- `global_terminal_socket`: Socket to bash stdin/stdout
- `active_terminal_sockets`: Set of connected WebSocket clients
- `terminal_command_lock`: Async mutex for write serialization

**Health Monitoring**:
- `monitor_terminal_health()` checks every 30 seconds
- Removes dead WebSocket connections
- Cleans up container after 30-second idle period (with no active clients)

### Migration from Old System

**Before (Isolated Sessions)**:
- Agent used `exec_run()` in `/app` directory (ephemeral)
- User had interactive bash in `/workspace` (persistent)
- No shared state—separate bash instances

**After (Shared Session)**:
- Both use `global_terminal_socket` to single bash
- Both work in `/workspace` (persistent)
- Full state sharing (cd, export, process tree)

**Changed Working Directory**:
- All references to `/app` replaced with `/workspace`
- `write_file_to_container()`: `/workspace/{file_path}`
- `_run_command_in_container()`: `workdir="/workspace"`

## Analyst Core & Internal Review (INSIGHTS Loop)

The **Analyst Core** provides an internal-first "reflection" path over Graphiti + EvidenceStore, separate from tool-heavy TASK execution. It is implemented in `app/agent/analyst_core.py` and exposed via:

- **`run_analyst_query(message: str, session_id: Optional[str]) -> AnalystCoreResult`**  
  Parses a natural-language INSIGHTS request, fetches internal evidence (EvidenceStore, wired for future Graphiti/Qdrant expansion), and synthesizes a markdown answer using dedicated prompts.
- **`run_analyst_query_stream(message: str, history: List[Dict[str, Any]], session_id: Optional[str])`**  
  Streaming version used by the conversational SSE path when `MessageIntent` is `INSIGHTS`, emitting `research_progress` and `evidence_collected` events before the final answer.
- **`run_internal_review(goal: str, session_id: Optional[str]) -> AnalystCoreResult`**  
  Goal-shaped wrapper that asks the Analyst Core to summarize existing internal **evidence, failures, lessons, and strategies** relevant to a given TASK goal.

### How internal review is wired into the Research Agent

- **Entry point:** `ManusEnhancedResearchAgent` in `app/agent/manus_enhanced_research_agent.py`.
- **Phase:** During **PHASE 1: ANALYZE**, `_analyze_goal(goal)` now calls `run_internal_review(goal, session_id)` **before** constructing the goal-analysis prompt.
- The result is stored in `self.agent_context.context_data["internal_review"]` as:
  - `summary`: Analyst Core’s final answer (markdown recap of existing knowledge).
  - `evidence_count`: number of `AnalystEvidenceItem` used.
  - `stats`: parsing/synthesis fallback flags and evidence stats from the Analyst Core.
- The goal-analysis prompt is then grounded with a truncated **“INTERNAL REVIEW SUMMARY”** block so Manus’ reasoning about complexity, tools, and approach is informed by what it already knows.

Net effect: every Manus autonomous research workflow now runs an **internal-first reflection step** over existing memory before planning external web/tool actions.

### How to exercise the Analyst Core and internal review

**From the conversational INSIGHTS path**

1. Send an INSIGHTS-style message through the unified conversational endpoint, e.g.:  
   - "what did you learn about graphiti agent memory?"  
   - "show me the failures from the last coding task"  
   - "just give me a quick recap"
2. The `MessageIntent` classifier routes `INSIGHTS` messages to `run_analyst_query_stream`.
3. You should see SSE events:
   - `research_progress` with phases: `analyst_parse`, `analyst_fetch`, `analyst_synthesis`.
   - `evidence_collected` for each internal evidence item.
   - Final `message_chunk` / `message_complete` containing the Analyst Core answer.

**From code (direct internal review for a goal)**

```python
from app.agent.analyst_core import run_internal_review

result = await run_internal_review(
    goal="Research the latest developments in AI agent frameworks",
    session_id="<optional-session-id>",
)

print(result.final_answer)          # Internal summary (markdown)
print(len(result.evidence_used))    # Number of evidence items consulted
print(result.stats)                 # Fallback flags, evidence_count, etc.
```

**From the Manus autonomous research workflow**

```python
from app.agent.manus_enhanced_research_agent import run_manus_autonomous_task

result = await run_manus_autonomous_task(
    "Research the latest developments in AI agent frameworks",
    require_approval=False,
)

analyze_phase = result["phases"]["analyze"]
```

- Logs will show:  
  - `🧠 Internal review completed for goal analysis (evidence_count=...)`  
  - Followed by `✅ Goal analysis completed - Complexity: ...`.
- `self.agent_context.context_data["internal_review"]` (visible from within the agent) contains the stored internal review summary and stats used to ground subsequent planning and tool selection.

## System Flow Summary

### 🔄 Primary User Journey
1. **User Interaction** → Chat UI components send requests
2. **API Gateway** → FastAPI routes handle different endpoints
3. **Agent Orchestration** → Research agents coordinate specialized agents
4. **Browser Automation** → Browser service handles web interactions
5. **Tool Execution** → Appropriate tools are selected and executed
6. **Memory Processing** → Results stored and learned from
7. **Reasoning & Planning** → Next steps determined through reasoning
8. **Response Generation** → Comprehensive results returned to user

### 🎯 Key Integration Points

- **Enhanced Research Agent** acts as the central orchestrator
- **Browser Manager** provides comprehensive web automation
- **Tool Ecosystem** offers 15+ specialized tools
- **Memory Systems** enable continuous learning
- **MetaGPT Integration** enables seamless build handoff
- **Sequential Thinking** handles complex reasoning tasks

### 🚀 Advanced Capabilities

- **Holistic Integration**: All components work together seamlessly
- **Cross-System Learning**: Memory systems share insights across sessions

This comprehensive architecture represents a fully integrated, intelligent research and development system with advanced automation, learning, and coordination capabilities.