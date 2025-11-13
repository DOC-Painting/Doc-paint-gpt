# Product Requirements Document — Manus-Style Research & Action Loop (v2)

## 1. Overview
We now have reliable research tooling (Google SERP, DOM capture, YouTube search/transcripts, vision analysis). This PRD defines the remaining Manus-style loop so the agent can synthesize findings, plan and execute actions, learn from outcomes, and keep humans firmly in the loop with a complete evidence trail.

## 2. Goals & Success Metrics

| Goal | Success Metric |
| --- | --- |
| Deliver structured research outputs | 100% of research runs produce the mandated four-section report with inline citations |
| Maintain auditable evidence | Every claim cites ≥ 1 `evidence_id`; evidence docket stored for all sessions |
| Drive actionable plans | ≥ 80% of research runs yield a stored plan graph with ≥ 2 actionable tasks |
| Safely execute actions | 0 high-impact actions taken without approval; tool outputs captured as evidence |
| Continuous learning | Strategy library accessed in ≥ 50% of planning steps within 30 days |
| Observability | Dashboards track click success, timeouts, YouTube usage, evidence quota compliance |

## 3. Scope

### 3.1 In Scope

- Evidence pipeline spanning DOM captures, screenshots/vision text, SERP metadata, YouTube transcripts, and tool outputs.
- Synthesis guard, citation engine, four-section report, evidence docket.
- Task planning with evidence-linked nodes stored in Neo4j, strategy retrieval from learning DB.
- Expanded tool execution with approval gates and execution recorder.
- Learning integration that generates strategy vectors fed back into planning.
- UI enhancements: Suggested next steps, evidence panels, approval UX.
- QA/monitoring instrumentation.

### 3.2 Out of Scope

- Additional browsing providers beyond existing stack.
- Natural language "chat" mode unrelated to research loop.
- Integration with external calendaring or CRM systems (future work).

## 4. Target Users

- **Primary:** Internal operators/researchers using Manus UI to conduct investigations.
- **Secondary:** Future enterprise customers relying on auditable AI research agents.

## 5. Pillar Breakdown & Functional Requirements

### Pillar 1: Evidence Aggregation & Synthesis

- **Evidence Collector** pulls:
  - DOM captures (HTML, excerpts, size metadata)
  - qwen3-vl `vision_analysis` + screenshot paths
  - SERP metadata & relevance scores
  - YouTube transcript payloads (video_id, summary, language, snippet, timestamps)
  - Tool execution results (stdout, diffs) via Execution Recorder (Pillar 3)
- **Normalizer** outputs canonical structure `{ evidence_id, type, source_url, title, summary, snippet_or_transcript, screenshot_path, captured_at, tool_metadata }`.
- **Evidence Store** persists in durable storage (e.g., Postgres/Neo4j hybrid or dedicated evidence DB).
- **Synthesis Guard** enforces:
  - ≥ 2 distinct domains (DOM + YouTube count as separate domains)
  - Each report section references at least one `evidence_id`
  - Missing quota triggers retry or user alert
- **Citation Engine** maps claims → footnotes (URL + timestamp or evidence anchor).
- **Report Generator** renders:
  - Mandatory four sections (Timeline Analysis, Responsibility Correlation, Skill Inference, Narrative Synthesis)
  - Evidence docket (JSON + Markdown) with direct links to raw artifacts.

### Pillar 2: Guided Action Planning

- Sequential thinking extension outputs task graph structure `{ task_id, action, dependencies, approvals_required, evidence_ids }`.
- Plan graph persisted in Neo4j for cross-session recall.
- **Strategy Retriever** queries vector DB populated by Pillar 4 to inject context-specific guidance before planning.
- UI checklist shows outstanding tasks, linked evidence, approval status.

### Pillar 3: Execution & Automation

- Tool catalog expanded (terminal, Git, code edit, HTTP requests) with explicit request/approval UI.
- Approval modals show diffs/previews; blocking for high-impact actions.
- **Execution Recorder** captures tool outputs (stdout/stderr, diffs, generated files) and emits them as new evidence entries.

### Pillar 4: Learning & Adaptation

- Complete `learning_integration.py`:
  - Session summaries (key insights, bottlenecks, metrics)
  - Efficiency stats (time to quota, success/failure ratios)
- **Strategy Curator** converts learnings into vectorized strategies (e.g., "For debug tasks, combine transcript + terminal output").
- Strategies stored in vector DB; retrieved by Pillar 2 before planning.

### Pillar 5: User Interaction & UI Enhancements

- Post-synthesis "Suggested Next Steps" cards (e.g., "Draft comparison table," "Create outreach email").
- Evidence panels: clicking an `evidence_id` reveals DOM excerpt, transcript snippet, vision summary, screenshot, tool output.
- Approval workflow integrated with plan checklist and browser events sidebar.

## 6. Data Flow Overview

1. **Research**: BrowserService captures DOM/YouTube/vision data → Evidence Collector → Normalizer → Evidence Store.
2. **Execution**: User-approved tool actions produce outputs → Execution Recorder → Evidence Collector.
3. **Synthesis**: Evidence Store → Synthesis Guard → Report & docket → UI.
4. **Planning**: Evidence Store + Strategy Retriever → Action Planner → Plan graph → UI.
5. **Learning**: Evidence Store + Plan graph → Strategy Curator → Strategy DB → back to Strategy Retriever.

## 7. UX Requirements

- Report view: four-section report with inline citations; button to download evidence docket.
- Evidence inspector: filter by type (DOM, YouTube, Vision, Tool) and open raw artifacts.
- Plan/approval UI: timeline of tasks, evidence references, approval modals.
- Sidebar enhancements: show new execution evidence entries in chronological feed.

## 8. Technical Considerations

- Evidence IDs: deterministic UUIDv5 (hash of source + timestamp) or generated IDs stored across systems.
- Storage: Postgres (evidence docket), Neo4j (plan graph), vector DB (strategies) — evaluate need for blob storage for large artifacts.
- Messaging between pillars via existing async pipeline (event bus) or orchestrated tasks.
- Security: approval gates require authenticated user sessions.
- Performance: Evidence collector should batch async fetches; synthesis guard runs once quota met; plan queries cached.

## 9. Analytics, QA & Observability

- **Metrics**: click success rate, overlay availability, YouTube search usage, number of evidence items per session, synthesis compliance, approval turnaround, execution error rates.
- **Alerts**: domain quota failures, citation gaps, repeated tool failures, prolonged browser timeouts.
- **Tests**:
  - Unit: evidence normalization, citation mapping, plan graph persistence.
  - Integration: research → synthesis → plan → execution → learning loop.
  - Regression: ensure transcripts and vision analyses appear in docket; approval pipeline blocking.

## 10. Implementation Timeline (Indicative)

1. Evidence collector & docket — 3 weeks
2. Synthesis guard & report renderer — 2 weeks
3. Plan graph & approval UI — 3 weeks
4. Execution recorder & tool expansion — 2 weeks
5. Learning integration & strategy DB — 2 weeks
6. QA/observability rollout — ongoing

## 11. Risks & Mitigations

| Risk | Mitigation |
| --- | --- |
| Evidence quota unmet | Guard triggers retry/manual assist; alerting |
| Citation gaps | Enforce `evidence_id` requirement; automated tests |
| Approval bottlenecks | Reminders in UI, optional auto-approve per environment |
| Strategy retrieval irrelevant | Weight by recency/success; fallback to defaults |
| Storage bloat from artifacts | Establish retention policy + archive to blob storage |

## 12. Open Questions

- Preferred storage for evidence docket (Postgres vs. blob store with index)?
- Approval granularity: per task, per plan, or per tool?
- Retention window for screenshots/transcripts? Archival strategy?
- How to handle confidential artifacts (masking/redaction) before external sharing?

## 13. Glossary

- **Evidence Collector**: Service aggregating all captured artifacts.
- **Evidence ID**: Unique identifier linking claims to raw evidence.
- **Synthesis Guard**: Validation layer enforcing quota & citation rules before report generation.
- **Strategy Curator/Retriever**: Feedback loop components transforming session learnings into reusable planning hints.
- **Execution Recorder**: Captures tool outputs and feeds them back as evidence.

## 14. Integration Mapping — Local Neo4j Deployment

### 14.1 Component Topology Overview

- **BrowserService** → captures SERP/DOM, screenshots with Rango overlays, vision analysis, YouTube results/transcripts; forwards artifacts to the Evidence Collector.
- **Evidence Collector & Normalizer** → ingest raw browser/tool outputs, normalize to canonical evidence schema, and persist records in the Evidence Store (Postgres primary; optional blob store for large artifacts).
- **Evidence Store** ↔ **Local Neo4j Graph** → relational layer holds evidence payloads and citations; Neo4j stores plan graphs, entity relationships, and exploration tracker state to support reasoning and UI queries.
- **Synthesis Guard & Report Generator** → pull normalized evidence, enforce quotas/citations, produce mandated four-section report plus docket.
- **Planning Engine** → consumes evidence + retrieved strategies, writes task graph nodes/edges to local Neo4j, and exposes plan metadata to the UI.
- **Execution Recorder** → captures approved tool executions (terminal, Git, HTTP, browser actions) and feeds outputs back into the evidence pipeline.
- **Learning Integration** → aggregates session metrics/outcomes, produces strategy vectors (stored in vector DB) feeding the Planning Engine.
- **Manus UI** → renders report, evidence inspector, plan/approval workflow, browser event sidebar; interacts with graph and relational stores through API layer.

### 14.2 Data Lifecycle Mapping

| Stage | Input | Processing | Output / Storage |
| --- | --- | --- | --- |
| Research Capture | SERP HTML, DOM excerpts, screenshots, transcripts, vision OCR | Evidence Collector normalizes payloads | Evidence Store (Postgres), artifact paths (blob store) |
| Evidence Validation | Normalized entries | Synthesis Guard enforces domain & citation quotas | Validated evidence set for reporting |
| Reporting | Validated evidence + citation graph | Report Generator renders four sections + docket | Markdown/JSON report, inline citations referencing evidence IDs |
| Planning | Validated evidence + strategy vectors | Planning Engine builds task graph with dependencies/approvals | Task graph persisted in local Neo4j |
| Execution | Approved tool actions | Execution Recorder captures outputs, normalizes as evidence | Evidence Store updates; Neo4j nodes tagged with execution references |
| Learning | Evidence history, plan graph, execution metrics | Learning Integration summarizes sessions, updates strategy vectors | Vector DB enriched with strategy embeddings |

### 14.3 Service Interaction Notes

1. **API Layer ↔ Local Neo4j**: REST/bolt client handles plan graph CRUD, exploration tracker checkpoints, and retrieval of related entities for synthesis prompts.
2. **Evidence Store ↔ Neo4j**: Evidence IDs referenced in plan nodes for cross-navigation; UI queries join relational evidence details with graph structure.
3. **Planning Engine ↔ Strategy DB**: Vector similarity queries inject relevant strategies before task graph creation; fallbacks defined when retrieval misses.
4. **UI ↔ Stores**: Report view fetches relational evidence with citation metadata; plan/approval panels query local Neo4j for task dependencies and approval states.
5. **Monitoring & QA Hooks**: Metrics emitted per service (browser capture success, synthesis compliance, approval turnaround) feed observability stack; alerts trigger when quotas/citations fail or graph writes error.

### 14.4 Operational Considerations
- **Local Neo4j Management**: Maintain snapshot/backup cadence aligned with evidence retention policy; monitor disk usage as plan graphs grow.
- **Env Configuration**: `.env` stores connection URI, auth, and bolt/http ports for local Neo4j alongside Postgres, vector DB, and external model keys.
- **Consistency Guarantees**: Evidence Store write acknowledged before related Neo4j node creation; retries on graph write failure to prevent dangling references.
- **Security & Access**: Enforce authenticated sessions for approval workflows; restrict Neo4j write operations to service accounts; audit logs capture plan changes and executed actions.
- **Performance**: Batch evidence writes where possible, leverage Neo4j indexes on `task_id`, `evidence_ids`, and `session_id`, and cache frequent plan queries for UI responsiveness.

### 14.5 File-to-File Integration Map

| Functionality | Current Implementation | Notes |
| --- | --- | --- |
| Evidence capture & browser automation | `OpenManus/app/browser_service.py` (auto DOM capture, overlay refresh, screenshot + vision analysis, YouTube search/transcript handling) | Provides raw artifacts for the Evidence Collector pipeline (per §5.1); dedicated collector/normalizer modules remain TODO. |
| Conversation orchestration & prompt enforcement | `OpenManus/app/api/conversational_chat.py`, `OpenManus/app/api/system_prompt.py` | Enforces four-section synthesis format, inserts sequential-thinking nudges, and routes browser/tool actions whose outputs must flow into evidence storage. |
| Local Neo4j session/strategy graph | `OpenManus/app/api/browser_memory_neo4j.py` | Manages local Neo4j driver, session graphs, strategy/failure retrieval; extend to store Manus plan graphs linking `evidence_ids`. |
| Learning feedback loop | `OpenManus/app/learning_integration.py` | Captures execution metrics, produces strategy vectors; integrates with strategy retriever before planning (per §14.1). |
| UI event surfacing | `manus_ui_frontend/src/components/BrowserEventsSidebar.jsx`, `manus_ui_frontend/src/components/ChatView.jsx`, `manus_ui_frontend/src/App.jsx` | Displays browser/tool events and will surface evidence/plan updates once Evidence Store + plan graph APIs are wired. |
| Evidence storage & citation guard | Pending modules (Evidence Collector, Normalizer, Synthesis Guard, Citation Engine) | Required per §5.1 and §14.2; implement as new services persisting to Postgres/blob store and validating quotas before report generation. |
| Execution recorder | Pending module | Needs to capture terminal/Git/browser tool outputs, normalize results, and re-ingest into Evidence Store (per §5.3). |
| Plan graph writer | Pending module (extend planner) | Planner must emit `{task_id, action, dependencies, approvals_required, evidence_ids}` nodes/edges into local Neo4j to satisfy §5.2 and §14.2. |
