# PRD: Data Analyst & Insights Core + TASK vs INSIGHTS Routing

## 1. Overview

We are introducing a **Data Analyst & Insights Core** and a **TASK vs INSIGHTS router** in the research/chat stack.

Today:

- All "researchy" messages essentially go through the same path and tend to trigger **Loops** (research / browser / build agents).
- There is no explicit path for "tell me what happened / what you know" queries that should query **internal memory only**.

Target state:

- A **router** classifies each message as:
  - `TASK` → goes to Research / Build / Coding Loops (existing agents).
  - `INSIGHTS` → goes to the **Data Analyst & Insights Core**.
  - `CHAT` → stays in normal conversational mode.
- The **Core** is an orchestrator that:
  - Parses the analyst query.
  - Fetches internal data (Graphiti/Neo4j + evidence store + Qdrant).
  - Optionally calls specialist tools (DataAnalysis agent, sequential thinking MCP).
  - Synthesizes a user-facing answer in the format they asked for.

This is a **brownfield integration** (add orchestrators & routing, reuse existing agents, memory, and MCP servers).

---

## 2. Goals / Non‑Goals

### 2.1 Goals

- **G1: Separate "doing work" from "reporting on work"**
  - Explicitly distinguish TASK vs INSIGHTS messages.
- **G2: Implement a Data Analyst & Insights Core**
  - Provide `run_analyst_query(...)` as a reusable orchestrator over internal memory.
- **G3: Prioritize internal memory for INSIGHTS**
  - INSIGHTS queries must **never** trigger browser/terminal/code by default.
- **G4: Reuse existing components**
  - Use:
    - `GraphitiClient` (Neo4j/Graphiti)
    - `DataAnalysis` agent
    - sequentialthinking MCP
  - No new bespoke memory or CoT engines.

### 2.2 Non‑Goals

- Not replacing existing **Research** or **Build** agents.
- Not redesigning the entire conversation router; this is an additional branch, not a rewrite.
- Not implementing a fully learned classifier initially (start with deterministic heuristics).
- Not defining every possible visualization/report template; start with a few core lenses.

---

## 3. User Stories

1. **INSIGHTS: Research recap**
   - As a user, I can ask:
     - "What did you learn about graphiti agent memory last time?"
   - The system:
     - Does **not** go to the web.
     - Pulls internal research/evidence about that topic.
     - Returns a summarized answer plus internal citations.

2. **INSIGHTS: Failure report**
   - As a user, I can ask:
     - "Show me the failures from the last coding task."
   - The system:
     - Fetches failures/errors associated with the last `(Task)` in Graphiti.
     - Returns a structured list of failures + root-cause summary + recommended next steps.

3. **INSIGHTS: Lessons learned**
   - As a user, I can ask:
     - "What lessons did we learn from the last 3 research sessions on X?"
   - The system:
     - Aggregates `(Lesson)` / `(Knowledge)` / `(Evidence)` nodes.
     - Uses sequential thinking if necessary to reason across sessions.
     - Returns a concise list of lessons and suggested behavior changes.

4. **TASK: Normal research**
   - As a user, I can ask:
     - "Research graphiti agent memory and tell me how it works."
   - The system:
     - Classifies as `TASK`.
     - Uses the Research Loop (possibly with Phase‑1 internal review later).
     - Continues to emit research events as today.

---

## 4. System Context & Architecture

### 4.1 Existing Components

- **Router / SSE**
  - `OpenManus/app/api/conversational_chat.py`
  - `OpenManus/app/api/research_chat.py`
- **Agents**
  - `OpenManus/app/agent/research_agent.py`
  - `OpenManus/app/agent/manus_enhanced_research_agent.py`
  - `OpenManus/app/agent/data_analysis.py` (`DataAnalysis` agent)
- **Memory / Graph**
  - `OpenManus/app/memory/graphiti_integration.py` → `GraphitiClient`
  - Evidence store, telemetry, Qdrant vector search.
- **Sequential thinking**
  - MCP server: `mcp-servers/src/sequentialthinking`
  - Integration helpers already used elsewhere.

### 4.2 New Components

1. **Intent classifier**
   - File: `OpenManus/app/api/conversational_chat.py`
   - New enum: `MessageIntent = {TASK, INSIGHTS, CHAT}`
   - New function:
     - `classify_message_intent(message: str, history: List[ChatMessage]) -> MessageIntent`
   - Used inside `conversational_stream` (and indirectly `research_stream`).

2. **Analyst Core module**
   - File: `OpenManus/app/agent/analyst_core.py`
   - Responsibilities:
     - Parse analyst query → `AnalystQueryParse`.
     - Fetch internal evidence → `AnalystEvidenceItem[]`.
     - Coordinate optional `DataAnalysis` tool calls.
     - Synthesize final answer → `AnalystCoreResult`.
     - Emit `research_progress` + `evidence_collected` events when streaming.

---

## 5. Functional Requirements

### 5.1 Intent Classification

- **FR1**: Every incoming message to `conversational_stream` must be classified as `TASK`, `INSIGHTS`, or `CHAT`.
- **FR2**: `INSIGHTS` intent must:
  - Route to `run_analyst_query_stream(...)`.
  - Not activate browser/terminal/code tools.
- **FR3**: `TASK` intent must continue to use the existing research/build orchestration.
- **FR4**: The classifier must be deterministic and easily debuggable (initially rule-based).

### 5.2 Analyst Query Parsing

- **FR5**: `parse_analyst_query(message)` must output:

  - `target_type`: `task | topic | session | global`
  - `target_identifier`: e.g., topic string, task ID, session ID.
  - `lens[]`: subset of:
    - `failures | timeline | lessons | strategy | overview`
  - `output_format`: one of:
    - `markdown_summary | bullet_list | timeline | json`

- **FR6**: Parsing should be implemented via LLM (e.g., DeepSeek) with a robust JSON schema and guardrails.

### 5.3 Internal Evidence Retrieval

- **FR7**: `fetch_internal_evidence(parsed, session_id)` must:
  - Use `GraphitiClient.run_cypher` to fetch:
    - Tasks, evidence, failures, lessons, strategies relevant to `target_type`/`target_identifier`.
  - Optionally augment with:
    - Evidence store (e.g., normalized research evidence),
    - Qdrant semantic matches.
- **FR8**: Output must normalize into `AnalystEvidenceItem[]` with:
  - `id, source, type, summary, created_at, quality_score, metadata`.

### 5.4 Optional Data Analysis

- **FR9**: When the lens or query indicates numeric/visual analysis (e.g., "trend", "distribution"):
  - The Core may invoke the `DataAnalysis` agent with a prepared dataset.
  - Results (e.g., chart paths, numeric findings) must be passed as `extra_analysis` into the synthesis step.

### 5.5 Synthesis Engine

- **FR10**: `synthesize_analyst_answer(...)` must:
  - Take the original query + `AnalystQueryParse` + evidence + `extra_analysis`.
  - Produce a final answer in the requested `output_format`.
- **FR11**: The synthesis prompt must clearly separate:
  - "What the user is asking" (target & lens),
  - "How the user is asking" (format/voice),
  - The internal data context.

### 5.6 Streaming & UI Events

- **FR12**: `run_analyst_query_stream(...)` must emit:
  - `research_progress` events for:
    - `phase: "analyst_parse"`,
    - `phase: "analyst_fetch"`,
    - `phase: "analyst_synthesis"`.
  - `evidence_collected` events for each `AnalystEvidenceItem` used.
- **FR13**: Final answer must be streamed as:
  - `message_chunk` → content,
  - `message_complete` → content + `session_id`.
- **FR14**: Existing UI wiring (`useAgentConnection`, Research Console panels) must display these events identically to normal research (they are internal-only, but UI doesn’t need to care).

---

## 6. Non‑Functional Requirements

- **NFR1**: Backward compatible – existing research and build flows must continue working.
- **NFR2**: Latency:
  - INSIGHTS queries should be noticeably faster than fresh web research (no browser spin-up).
- **NFR3**: Observability:
  - Log classifier decisions and the main phases of `run_analyst_query` with trace IDs.
- **NFR4**: Safety:
  - No external web or terminal tools in INSIGHTS by default.
  - If the Core decides more data is needed, it should return "data is insufficient, consider running a new research task" rather than auto-starting the browser.

---

## 7. Data Contracts (Summary)

- **`AnalystQueryParse`**
  - `target_type: "task" | "topic" | "session" | "global"`
  - `target_identifier: string | null`
  - `lens: string[]`
  - `output_format: string`

- **`AnalystEvidenceItem`**
  - `id: string`
  - `source: "graphiti" | "evidence_store" | "qdrant" | "telemetry"`
  - `type: "knowledge" | "evidence" | "failure" | "lesson" | "strategy"`
  - `summary: string`
  - `created_at?: string`
  - `quality_score?: number`
  - `metadata: object`

- **`AnalystCoreResult`**
  - `final_answer: string`
  - `evidence_used: AnalystEvidenceItem[]`
  - `stats: object`

---

## 8. Open Questions / Future Work

- Should the INSIGHTS classifier look at **conversation history** (e.g., "and now summarize that") more deeply?
- How should we surface **staleness** of internal knowledge in analyst answers (e.g., badges / warnings)?
- When Research/Build agents need internal review (Phase‑1 `run_internal_review`), should they:
  - Call `run_analyst_query` with special parameters, or
  - Use a lighter-weight internal-only variant?

---

## 9. Phasing

1. **Phase A – Routing & Core skeleton**
   - Implement `MessageIntent` + `classify_message_intent`.
   - Create `analyst_core.py` with empty but wired `run_analyst_query_stream` that returns a stub answer.
   - Confirm UI path works and INSIGHTS queries bypass tools.

2. **Phase B – Query parsing & evidence retrieval**
   - Implement `parse_analyst_query` (LLM-based).
   - Implement `fetch_internal_evidence` using `GraphitiClient` and existing evidence store.
   - Emit progress & evidence events to the UI.

3. **Phase C – Synthesis & DataAnalysis integration**
   - Implement `synthesize_analyst_answer`.
   - Integrate `DataAnalysis` agent for advanced numeric/visual queries.
   - Tune prompts for high-quality reports.

4. **Phase D – Integration with Phase‑1 Internal Review**
   - Allow `ResearchAgent` / `ManusEnhancedResearchAgent` to call `run_analyst_query` (or a variant) as part of their **internal-first** review (Phase 1 SOP).
