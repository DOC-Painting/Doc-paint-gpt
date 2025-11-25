# Agent 02 ↔ Agent 03 Data Flow

This document describes the end-to-end data flow between:

- **Agent 02: Data Analyst (DataAnalystAgent)**
- **Agent 03: Builder / MetaGPT implementation loop**

in the One Flow architecture, focusing on the handoff from human-reviewed spec kit to autonomous building inside the `manus-sandbox` Docker workspace.

---

## 1. High-Level Flow

```text
[End of Loop 1]
DataAnalystAgent + ResearchSynthesisResult
  ↓  (5 spec files written to /workspace/session_{id})
[HITL]
  ↓  /api/specs/approve or /api/specs/reject
[Loop 2 Entry]
  ↓  Spec Execution API / MetaGPT Handoff
MetaGPT Builder Team
  ↓  Reads spec kit from /workspace/session_{id}
  ↓  Executes terminal + editor actions in manus-sandbox
  ↓  Writes code & artifacts back to /workspace/session_{id}
  ↓  Emits progress, logs, and QA results
```

Key principle:

- **Agent 02 produces specs; Agent 03 consumes specs.**
  - Agent 02 never builds or runs code.
  - Agent 03 never invents requirements: it obeys the spec kit (`constitution.md`, `spec.md`, `plan.md`, `tasks.md`, `research.md`).

---

## 2. Loop 1 Exit: What Agent 02 Produces

By the end of `/api/research/with_analysis` + HITL review, the following invariants hold:

1. **Spec kit files exist on disk** under:

   ```text
   /workspace/session_{session_id}/constitution.md
   /workspace/session_{session_id}/spec.md
   /workspace/session_{session_id}/plan.md
   /workspace/session_{session_id}/tasks.md
   /workspace/session_{session_id}/research.md
   ```

2. **User has had a chance to edit** these files in the UI:
   - The UI exposes clickable links backed by `file_paths` from the `awaiting_approval` SSE.
   - Edits are written back to the same paths in `/workspace/session_{session_id}`.

3. **Approval signal is sent via**:

   ```http
   POST /api/specs/approve
   {
     "session_id": "session_...",
     "constitution_md": "...",
     "spec_md": "...",
     "plan_md": "...",
     "tasks_md": "...",
     "research_md": "...",
     "data_analyst_report": { ... },
     "research_metadata": { ... }
   }
   ```

4. Backend responds with a MetaGPT-ready status:

   ```json
   {
     "status": "approved",
     "session_id": "session_...",
     "next_step": "metagpt_implementation",
     "message": "Specs approved. Ready to send to MetaGPT for implementation."
   }
   ```

At this moment, **control passes from Agent 02 to Agent 03**.

---

## 3. Loop 2 Entry: Builder / MetaGPT Contract

Agent 03 (Builder) assumes the following contract from Agent 02 + HITL:

- **Inputs:**
  - `session_id` (e.g. `session_1700000000`)
  - Workspace directory: `/workspace/session_{session_id}`
  - Spec files:
    - `constitution.md` – safety rules & project guardrails.
    - `spec.md` – WHAT & WHY in user-story form.
    - `plan.md` – phased implementation strategy.
    - `tasks.md` – ordered task list for execution (terminal + editor).
    - `research.md` – background research and citations.

- **Responsibilities:**
  - Interpret `plan.md` and `tasks.md` into a concrete execution plan.
  - Respect all constraints in `constitution.md`.
  - Implement the system described in `spec.md`, using `research.md` as reference.
  - Operate entirely **within** `/workspace/session_{session_id}`.
  - Report progress, errors, and completion back to the UI.

### 3.1 Execution environment

Loop 2 runs inside a persistent sandbox container (conceptually):

- Container: `manus-sandbox`
- Mounted workspace volume (host path may vary):

  ```text
  /workspace/session_{session_id}/  # inside container
  ```

- Terminal integration:
  - The UI connects via WebSocket (`/api/terminal-ws`) to an interactive bash session in the container.
  - `TERM=xterm-256color` is used for full TUI compatibility.

- Editor integration:
  - An LLM-powered coder (e.g., qwen3-coder) edits files under `/workspace/session_{session_id}`.
  - Changes are visible in the UI file explorer immediately.

Agent 03 coordinates **terminal + editor** actions according to `tasks.md`.

---

## 4. Data Flow: From Spec Kit to Actions

### 4.1 Reading specs

At the start of Loop 2, the Builder reads:

```text
constitution_path = /workspace/session_{session_id}/constitution.md
spec_path         = /workspace/session_{session_id}/spec.md
plan_path         = /workspace/session_{session_id}/plan.md
tasks_path        = /workspace/session_{session_id}/tasks.md
research_path     = /workspace/session_{session_id}/research.md
```

These are treated as **primary sources of truth**:

- `constitution.md` → injected into Builder’s system prompts as non-negotiable rules.
- `spec.md` → defines user scenarios & acceptance criteria.
- `plan.md` → determines phases and ordering of work.
- `tasks.md` → enumerates granular actions that must be executed.
- `research.md` → used when the Builder needs deeper context or citations.

### 4.2 Driving terminal + editor

For each task in `tasks.md`, Agent 03 decides:

- **Terminal action?** → Use the sandbox bash (Linux-Buster) to run commands:
  - `pip install ...`
  - `npm install ...`
  - `git init`, `pytest`, etc.
- **Editor action?** → Use LLM-coder to:
  - Create files and directories.
  - Implement classes, APIs, or CLIs.
  - Modify existing code according to plan.

Progress is streamed back to the UI through:

- Terminal output streamed via WebSocket.
- Optional status SSE events (e.g., `build_progress`, `build_complete`).

---

## 5. Guardrails: Role of constitution.md

`constitution.md` is the **safety and policy anchor** for Loop 2:

- It specifies:
  - Allowed directories and file patterns.
  - Policies for secrets (`.env`, API keys, WiFi credentials).
  - Constraints on network access and dependency installation.
- The Builder must:
  - Never violate the rules defined in `constitution.md`.
  - Abort or ask for clarification if a task conflicts with guardrails.

This ensures Agent 03 remains aligned with the human’s safety and privacy requirements that were explicitly encoded by Agent 02 + HITL.

---

## 6. Feedback & Iteration

If the build fails or the result is unsatisfactory, feedback flows back toward Loop 1:

1. **Build issues logged** in the Loop 2 telemetry (e.g., failed commands, test failures).
2. A QA/verification agent can:
   - Capture browser screenshots via BrowserService.
   - Analyze UI/behavior with vision LLM.
   - Record failures back into Graphiti / EvidenceStore as new evidence.
3. Loop 1 can be called again with a refined query or additional constraints, generating updated specs.

In this way, Agent 02 (Data Analyst) and Agent 03 (Builder) participate in a **closed-loop system**:

- Agent 02 learns from HITL edits and build outcomes (through learning/curiosity integrations).
- Agent 03 adapts its execution strategies based on previous runs and updated constitutions.

---

## 7. Summary of Agent Boundaries

- **Agent 02 (Data Analyst):**
  - Consumes research evidence and graph facts.
  - Produces spec kit files + DataAnalystInsights.
  - Mediates HITL review and approval.
  - Does **not** run code.

- **Agent 03 (Builder / MetaGPT):**
  - Consumes spec kit files from `/workspace/session_{session_id}`.
  - Executes terminal + editor actions to implement the system.
  - Obeys `constitution.md` as a hard constraint.
  - Produces code, tests, and runtime artifacts.

The **handoff boundary** is the combination of:

1. **Approved spec kit** (5 markdown files) in the shared workspace.
2. **Explicit approval signal** from `/api/specs/approve`.

Once both are present, Agent 03 has everything it needs to build, and Agent 02 can treat the current Loop 1 as complete.
