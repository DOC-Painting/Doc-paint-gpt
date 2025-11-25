# Agent 01 ↔ Agent 02 Data Flow

This document describes the end-to-end data flow between:

- **Agent 01: Researcher (OpenManus ResearchAgent)**
- **Agent 02: Data Analyst (DataAnalystAgent)**

in the unified research + spec-kit pipeline driven by the `/api/research/with_analysis` endpoint.

---

## 1. High-Level Flow

```text
Frontend (UI)
  ↓  (SSE connect)
/api/research/with_analysis
  ↓
[Phase 1] ResearchAgent (Agent 01)
  ↓  evidence, browser metrics, DOM, screenshots
[Phase 2] DataAnalystAgent (Agent 02)
  ↓  recommendation + insights
[Phase 3] Research Synthesis (synthesize_structured_understanding)
  ↓  ResearchSynthesisResult
[Phase 4] Spec Kit Generation (5 markdown files)
  ↓  Files in /workspace/session_{session_id}
[Phase 5] HITL Review & Approval (UI)
  ↓  /api/specs/approve or /api/specs/reject
[Loop 2] Builder / MetaGPT implementation
```

Key properties:

- **Single entrypoint**: `/api/research/with_analysis` orchestrates the full Loop 1 flow.
- **Streaming**: UI receives structured SSE events instead of raw text dumps.
- **Spec-kit output**: Always ends in 5 markdown files suitable for HITL + Builder.

---

## 2. Phase 1 – ResearchAgent (Agent 01)

**Entrypoint:**

```http
POST /api/research/with_analysis
{
  "query": "Build an MCP server",
  "session_id": "research_123..."  // or auto-generated
}
```

**Core responsibilities:**

- Interpret the user query and decide on research strategy.
- Use browser-use + BrowserService for:
  - `web_search`
  - navigation / `go_to_url`
  - `click_element`, `input_text`, `scroll_*`
  - `extract_content`
- Optionally use **Crawl4AI** (`crawl4ai` tool) for deep markdown extraction of high-value URLs.
- Accumulate research evidence (DOM captures, SERP, vision, browser actions) via the EvidenceCollector.
- Optionally activate **sequential thinking** via a Dockerized MCP server.

### 2.1 ResearchAgent tools

`OpenManus/app/agent/research_agent.py` configures:

- `BrowserUseTool` → BrowserService (Playwright + Docker Chrome)
- `WebSearch` → HTTP-based search (non-interactive)
- `Crawl4aiTool` → deep markdown extraction (via crawl4ai package)
- `PythonExecute`, `StrReplaceEditor`, `AskHuman`, `PlanningTool`, `Terminate`

### 2.2 Sequential thinking (Docker MCP)

- Integration: `SequentialThinkingIntegration` (`OpenManus/app/agent/sequential_thinking_integration.py`).
- Connects to the Node MCP server running **inside Docker**:

```python
await self.mcp_clients.connect_stdio(
    command="docker",
    args=[
        "exec",
        "-i",
        "manus-sequential-thinking",
        "node",
        "dist/index.js",
    ],
    server_id="sequential_thinking",
)
```

- `ResearchAgent._activate_sequential_thinking` calls `think_complex_research(...)` with:
  - `research_plan` (derived from recent messages)
  - list of available tool names
  - agent state metadata

- The full MCP result is persisted on the agent:

```python
sequential_thinking_result: Optional[Dict[str, Any]]
```

This is later exposed to the UI via SSE (see Section 5).

### 2.3 Evidence collection (Agent 01 side)

**BrowserService** (`OpenManus/app/browser_service.py`) emits raw evidence objects via:

- `EvidenceCollector.collect_dom_capture`
- `EvidenceCollector.collect_vision_analysis`
- `EvidenceCollector.collect_serp_metadata`
- `EvidenceCollector.collect_browser_action`
- `EvidenceCollector.collect_performance_report`
- `EvidenceCollector.collect_security_report`

Evidence is stored in-memory by `EvidenceCollector` and can be normalized+persisted by:

- `EvidenceNormalizer.normalize_evidence`
- `EvidenceStore.store_evidence`

For `/api/research/with_analysis`, the **primary evidence used downstream** is:

- `research_results["evidence"]`: list of `AnalystEvidenceItem` or equivalent structures.

ResearchAgent currently guarantees that at least one `AnalystEvidenceItem` is produced even if `run()` only returns a string summary.

---

## 3. Phase 2 – DataAnalystAgent (Agent 02)

**Class:** `OpenManus/app/agent/data_analyst_agent.py`

**Inputs from Phase 1:**

- `research_query`: original query string
- `browser_metrics`: from `browser_service.get_performance_metrics()`
- `screenshots`: screenshot paths or base64
- `dom_data`: from `browser_service.get_dom_structure()`
- `evidence_items`: list of `AnalystEvidenceItem` (or empty)
- `rango_hints` / native highlight metadata
- `session_id`

**Core method:**

```python
analyst_insights = await data_analyst.analyze_research_results(
    research_query=request.query,
    browser_metrics=research_results.get("browser_metrics"),
    screenshots=research_results.get("screenshots"),
    dom_data=research_results.get("dom_data"),
    evidence_items=research_results.get("evidence"),
    rango_hints=research_results.get("rango_hints", []),
    session_id=session_id,
)
```

**Output:** `DataAnalystInsights` containing:

- `browser_metrics`: performance summary
- `dom_analysis`: accessibility/structure summary
- `visual_analysis`: screenshots + hint coverage + UI quality score
- `recommendation`: `'proceed'` or `'more_research_needed'`
- `reasoning`: natural language explanation
- `confidence`: 0–1
- `suggested_queries`: if more research is required

This is streamed to the UI via `analyst_insights` SSE.

---

## 4. Phase 3 – Research Synthesis

**Module:** `OpenManus/app/agent/research_synthesis.py`

**Function:**

```python
synthesis = await synthesize_structured_understanding(
    goal=request.query,
    evidence=research_results.get("evidence", []),
    telemetry=research_results.get("telemetry", {}),
)
```

This produces a `ResearchSynthesisResult` with:

- Narrative overview
- Key concepts
- Build plan
- Tool recommendations
- Guardrails / failures to avoid
- Source evidence references
- Research metadata
- **Plus**: 5 spec-kit markdown fields:
  - `constitution_md`
  - `spec_md`
  - `plan_md`
  - `tasks_md`
  - `research_md`
  - 'requirements_txt'

### 4.1 Spec-kit philosophy

The markdown files follow the GitHub **spec-kit** templates:

- `constitution.md`: non-negotiable guardrails & constraints.
- `spec.md`: WHAT/WHY user stories + acceptance criteria.
- `plan.md`: HOW (technical plan, phases).
- `tasks.md`: execution checklist for Builder agents.
- `research.md`: research findings, decisions, alternatives.

These are fully HITL-editable and used directly by Loop 2.

---

## 5. Phase 4 – Spec File Generation & Workspace Write

**Location:** `OpenManus/app/api/research_with_analyst.py` (Phase 4)

After synthesis:

1. Files are assembled in a dict:

   ```python
   spec_files = {
       "constitution": synthesis.constitution_md,
       "spec": synthesis.spec_md,
       "plan": synthesis.plan_md,
       "tasks": synthesis.tasks_md,
       "research": synthesis.research_md,
   }
   ```

2. Written to the Docker workspace:

   ```python
   workspace_dir = Path("/workspace")
   session_dir = workspace_dir / f"session_{session_id}"
   session_dir.mkdir(parents=True, exist_ok=True)

   for file_name, content in spec_files.items():
       file_path = session_dir / f"{file_name}.md"
       with open(file_path, "w", encoding="utf-8") as f:
           f.write(content)
   ```

3. For each file, an SSE event is emitted:

   ```json
   event: spec_file_generated
   data: {
     "file": "spec.md",
     "size": 12345,
     "preview": "...first 200 chars...",
     "path": "/workspace/session_<id>/spec.md"
   }
   ```

4. Completion summary:

   ```json
   event: spec_generation_complete
   {
     "files_generated": ["constitution","spec","plan","tasks","research"],
     "workspace_dir": "/workspace/session_<id>",
     "file_paths": { "spec": "/workspace/session_<id>/spec.md", ... }
   }
   ```

This is what makes the spec files **clickable & editable** in the UI.

---

## 6. Phase 5 – HITL Review & Approval (Handoff Boundary)

Final SSE before HITL:

```json
event: awaiting_approval
{
  "session_id": "<id>",
  "specs": {
    "constitution_md": "...",
    "spec_md": "...",
    "plan_md": "...",
    "tasks_md": "...",
    "research_md": "..."
  },
  "file_paths": {
    "constitution": "/workspace/session_<id>/constitution.md",
    "spec": "/workspace/session_<id>/spec.md",
    "plan": "/workspace/session_<id>/plan.md",
    "tasks": "/workspace/session_<id>/tasks.md",
    "research": "/workspace/session_<id>/research.md"
  },
  "workspace_dir": "/workspace/session_<id>",
  "message": "Review the specifications. Edit any file as needed, then click '🚀 Build This' to start the build.",
  "edit_instructions": "You can edit constitution.md, spec.md, plan.md, tasks.md, and research.md directly in the UI. Changes are saved to the session workspace and will be used by the Builder agent.",
  "data_analyst_report": {
    "recommendation": "proceed" | "more_research_needed",
    "confidence": 0.0–1.0,
    "reasoning": "...",
    "performance_score": ..., 
    "ui_quality_score": ..., 
    "accessibility_issues": [...]
  },
  "research_metadata": {
    "evidence_count": <int>,
    "screenshots_count": <int>,
    "session_id": "<id>",
    "timestamp": "..."
  }
}
```

**UI responsibility:**

- Render all 5 spec files with full markdown editors.
- Use `file_paths` to tie edits back to real files in `/workspace/session_<id>`.
- Present `data_analyst_report` alongside the specs.
- Provide actions:
  - Approve → `POST /api/specs/approve`
  - Reject / Request changes → `POST /api/specs/reject`

---

## 7. SSE Events Overview (for Side Panels)

The research endpoint emits several structured SSE event types:

### 7.1 Sequential thinking (Reasoning panel)

```json
event: sequential_thinking
{
  "reasoning_steps": ["...", "..."],
  "final_solution": "...",
  "confidence": <float>,
  "mode": "sequential_thinking" | "...",
  "fallback": false
}
```

### 7.2 Evidence snapshot (Evidence panel)

```json
event: evidence_snapshot
{
  "session_id": "<id>",
  "items": [
    {
      "id": "evidence_0",
      "source": "research_session" | "telemetry" | "evidence_store",
      "type": "knowledge" | "evidence" | "failure" | "lesson" | "strategy",
      "summary": "...first 500 chars...",
      "created_at": "..." | null,
      "quality_score": 0.0–1.0 | null,
      "metadata": { "title": "...", "domain": "...", "source_url": "..." }
    }
  ]
}
```

### 7.3 Analyst insights (Analysis panel)

```json
event: analyst_insights
{
  "performance_score": ..., 
  "ui_quality_score": ..., 
  "accessibility_issues": [...],
  "recommendation": "proceed" | "more_research_needed",
  "reasoning": "...",
  "confidence": 0.0–1.0
}
```

### 7.4 Spec generation events (Spec panel)

- `spec_file_generated`
- `spec_generation_complete`
- `awaiting_approval`

These are used to drive the ResearchSpecPanel UI and HITL workflow.

---

## 8. Loop 2 Handoff (Builder / MetaGPT)

After the user approves via:

```http
POST /api/specs/approve
{
  "session_id": "<id>",
  "constitution_md": "...",
  "spec_md": "...",
  "plan_md": "...",
  "tasks_md": "...",
  "research_md": "...",
  "data_analyst_report": {...},
  "research_metadata": {...}
}
```

The backend responds with:

```json
{
  "status": "approved",
  "session_id": "<id>",
  "next_step": "metagpt_implementation",
  "message": "Specs approved. Ready to send to MetaGPT for implementation."
}
```

Loop 2 (implementation) assumes the Builder agent will:

- Read the spec-kit files from `/workspace/session_<id>/`.
- Use `constitution.md` as non-negotiable guardrails.
- Use `plan.md` + `tasks.md` to drive terminal and editor actions.

This cleanly separates **Loop 1 (Research + Spec)** from **Loop 2 (Build)** while keeping a shared, persistent workspace.
