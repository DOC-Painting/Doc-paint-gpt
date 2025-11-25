# OpenManus System Map & Gap Analysis

## 1. Request Flow Mapping

### UI Layer (`useOpenManus.ts`)
*   **Entry Point:** `startResearch(query, sessionId)`
*   **Action:** Dispatches `START_RESEARCH` or `CONTINUE_RESEARCH`.
*   **Communication:** Opens `EventSource` connection to `http://localhost:8002/api/research/with_analysis`.
*   **State:** Maintains `messages` array in React state, but this is ephemeral and lost on refresh unless rehydrated (which is currently not implemented).

### Backend Layer (`research_with_analyst.py`)
*   **Endpoint:** `POST /api/research/with_analysis`
*   **Session Handling:** Accepts `session_id` or generates a new one.
*   **Agent Instantiation:** `research_agent = ResearchAgent()` (Created fresh for **every** request).
*   **Execution:** Calls `research_agent.arun_stream(messages=[Message(role="user", content=query)], session_id=session_id)`.
*   **Gap:** The `messages` list is constructed *only* from the current query. Previous messages in the session are **ignored**.

### Agent Layer (`ResearchAgent.py`)
*   **Initialization:** Sets up tools (Browser, Search, Python, etc.).
*   **Execution:** `arun_stream` receives the single-message list.
*   **Memory:** `self.memory.messages` is set to this single message.
*   **Learning:** `_learn_from_session` stores patterns in `self.research_sessions` (in-memory dict), which is **lost** when the request ends because the agent instance is destroyed.

---

## 2. Missing Component: Conversation History Storage

The system currently lacks a persistent store for conversational turns.

*   **Current State:**
    *   **Redis:** Used for `BrowserSession` (browser state, snapshots), but **not** for chat history.
    *   **Neo4j (`LoopTracker`):** Tracks *events* (actions, decisions, failures) but **not** the linear chat history needed for context.
    *   **Postgres (`EvidenceStore`):** Stores *evidence* (documents, content) but **not** chat messages.

*   **Required Implementation:**
    *   A mechanism to save User and Assistant messages to a persistent store (Redis or Postgres) keyed by `session_id`.
    *   Logic in `research_with_analyst.py` to retrieve this history and pass the full context to `ResearchAgent`.

---

## 3. Unused & Underutilized Code

### `LoopTracker.py` (Neo4j)
*   **Status:** Partially Used (Write-only).
*   **Used:** `track_loop1_research`, `track_data_analyst_decision` are called to write events to Neo4j.
*   **Unused:**
    *   `query_cross_loop_learnings`: Designed to fetch insights from Loop 2 (Implementation) to inform Loop 1 (Research). **Never called.**
    *   `query_prevention_strategies`: Designed to fetch failure patterns to prevent recurrence. **Never called.**
    *   `get_loop_statistics`: **Never called.**

### `ResearchAgent.py` (Learning)
*   **Status:** Disconnected.
*   **Issue:** `_learn_from_session` saves to `self.research_sessions` (in-memory).
*   **Gap:** It does **not** read from `LoopTracker`'s Neo4j data to actually apply cross-session learning. The "learning" is effectively reset every request.

### `QdrantStore.py`
*   **Status:** Used for Tools, potentially underused for RAG.
*   **Used:** `load_browser_use_tools.py` loads tools.
*   **Gap:** While `ResearchAgent` has `_ensure_sequential_thinking_tool`, it's unclear if it actively uses Qdrant for *retrieving* relevant past research findings (RAG) during the `think` process, beyond just tool selection.

---

## 4. Recommendations

1.  **Implement History Store:** Add a Redis-based chat history manager.
    *   `save_message(session_id, role, content)`
    *   `get_history(session_id) -> List[Message]`
2.  **Wire Up History:** Update `research_with_analyst.py` to fetch history and pass it to `ResearchAgent`.
3.  **Connect Learning Loop:** Modify `ResearchAgent` to call `LoopTracker.query_prevention_strategies()` during initialization to actually use the persisted lessons.
