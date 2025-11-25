# Implementation Plan - Clarifying Questions & Transparency

## Goal Description
Enable the Research Agent to ask natural language clarifying questions to the user *before* or *during* research when the query is ambiguous. This requires persisting conversation history and updating the UI to support this interaction. Additionally, improve UI transparency regarding agent actions.

## User Review Required
> [!IMPORTANT]
> This change introduces a new dependency on Redis for conversation history. Ensure Redis is running.

## Proposed Changes

### Backend - Persistence Layer
#### [NEW] [history_store.py](file:///home/thedoc/metagpt/OpenManus/app/memory/history_store.py)
- Create `RedisHistoryStore` class.
- Methods: `save_message(session_id, role, content)`, `get_history(session_id)`.

### Backend - API Layer
#### [MODIFY] [research_with_analyst.py](file:///home/thedoc/metagpt/OpenManus/app/api/research_with_analyst.py)
- Initialize `RedisHistoryStore`.
- On request start: Load history from store.
- Pass full history to `ResearchAgent`.
- Save new User message to store.
- Save Assistant responses/questions to store.
- Handle "clarification" state in the loop.

### Agent Layer
#### [MODIFY] [research_agent.py](file:///home/thedoc/metagpt/OpenManus/app/agent/research_agent.py)
- Update `think()` to include an "Ambiguity Check" step.
- If ambiguous, return a `ClarificationRequest` instead of a tool call.
- Add `AskHuman` tool usage guidance to system prompt.

### Frontend - UI Layer
#### [MODIFY] [MessageList.jsx](file:///home/thedoc/metagpt/manus_ui_frontend/src/components/MessageList.jsx)
- Add styling for `clarification` message type (e.g., distinct color/icon).

#### [MODIFY] [useOpenManus.ts](file:///home/thedoc/metagpt/manus_ui_frontend/src/hooks/useOpenManus.ts)
- Handle `CLARIFICATION_REQUEST` event type from SSE.

### Documentation
#### [MODIFY] [AGENT_01_RESEARCHER_OPENMANUS.md](file:///home/thedoc/metagpt/AGENT_01_RESEARCHER_OPENMANUS.md)
- Update "Research Workflow" to include "Phase 0: Clarification".
- Update "Input Contract" to show history usage.

## Verification Plan

### Automated Tests
- Unit test for `RedisHistoryStore`.
- Mock test for `ResearchAgent` ambiguity detection.

### Manual Verification
1.  **Ambiguity Test:** Send a vague query like "Build it".
    *   *Expected:* Agent asks "What do you want to build?"
2.  **Context Test:** Reply "A todo app".
    *   *Expected:* Agent remembers "Build it" + "A todo app" and starts research for a Todo App.
3.  **Persistence Test:** Refresh the page (simulated).
    *   *Expected:* History is preserved (if UI rehydration is implemented, otherwise verify in Redis).
