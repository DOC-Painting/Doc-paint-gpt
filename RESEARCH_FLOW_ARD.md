# Research Flow Enforcement ARD

## 1. Purpose

Document the architecture required to implement the perfected research flow: enforce the "plan → SERP triage → multi-source deep dive → synthesis" loop while augmenting the existing screenshot and vision pipeline.

## 2. Key Components

- **Conversational Stream Orchestrator** (`app/api/conversational_chat.py`)
  - Manages LLM conversation state, tool execution, gating logic, and synthesis prompts.
- **Browser Service** (`app/browser_service.py`)
  - Provides navigation, screenshot capture, DOM extraction, and overlay refresh.
- **SERP Parser Helper** *(new)*
  - Parses SERP DOM, extracts top-N organic results, computes relevance signals, and formats observations.
- **DOM Capture Manager** *(new internal helper)*
  - Wraps `extract_content`, applies content-aware truncation (≤500 KB), compression, and metadata tagging.
- **Exploration Tracker** *(new state structure)*
  - Maintains successful DOM captures, distinct domains, failure counts, and override flags per session.
- **Observation Logger**
  - Extends existing logging/SSE pipeline to emit structured JSON events and metrics for downstream alerting.

## 3. Data Contracts

| Producer | Consumer | Payload | Notes |
| --- | --- | --- | --- |
| SERP Parser | Conversation history | `{results: [{title, url, snippet, relevance_score}], query, captured_at}` | Stored as observation + streamed summary |
| DOM Capture Manager | Tool result wrapper | `{html, text_excerpt, truncated, size_bytes, url, captured_at}` | Combined with screenshot/vision payload |
| Exploration Tracker | Orchestrator | `{successful_domains, failure_counts, overrides}` | Drives gating decisions |
| SSE Streamer | Frontend | Concise JSON events | Includes progress indicators and capture summaries |

## 4. Control Flow Overview

1. **Plan Phase**
   - Sequential-thinking call validated.
   - System reminder instructs initiation of browser actions.
2. **Search Phase**
   - LLM issues `web_search` → Browser Service executes.
   - SERP Parser auto-runs, storing top 5 organic results with relevance hints.
   - Failure fallback uses vision-only extraction with warning log.
3. **Exploration Loop**
   - For each selected SERP result:
     - `navigate`/`click_element` triggers automatic DOM capture.
     - DOM + screenshot/vision appended to history.
     - Exploration Tracker updates success/failure counts.
   - Loop blocks synthesis until ≥2 successful DOM captures or override command recorded.
4. **Synthesis Phase**
   - System summary lists sources and provides comparison template.
   - LLM must cite sources; low-confidence output triggers another loop iteration.

## 5. Error Handling & Resilience

- **SERP Parsing Failure**
  - Retry once with alternate selectors.
  - Fallback: vision-only extraction + warning in log and user-visible notice.
- **DOM Capture Failure**
  - Retry with `page.evaluate`.
  - After two failures, record failure, increment tracker, and prompt LLM to choose different result.
  - Upon three consecutive domain failures, emit a structured JSON log entry with `level="ALERT"` for external monitors, then continue with available data.
- **Quota Override**
  - `/skip_quota` command accepted only from user or authorised automation; store audit entry.

## 6. Performance Targets

- ≤5 seconds per navigation cycle (parallel screenshot + DOM capture where feasible).
- DOM payload ≤500 KB (post-truncation/compression).
- Maintain session token usage with auto-summarisation when nearing limits.

## 7. Observability & Metrics

- Log fields: `action`, `status`, `duration_ms`, `payload_size`, `error_category`.
- Derived metrics: SERP parse success rate, DOM capture success rate, average loop iterations, override count.
- SSE enhancements: progress indicators, concise capture summaries, final research summary stub.

## 8. Frontend Considerations

- Continue auto-switching to browser view on tool execution.
- Display progress indicators and collapsible "Research Summary" section fed by SSE events.
- Keep "Jump to latest" control active; ensure long transcripts remain scrollable.

## 9. Security & Privacy

- Sanitize stored HTML/text (strip sensitive tokens, enforce size limits).
- Ensure logs omit user secrets and redact query parameters when necessary.

## 10. Decisions & Follow-ups

- **SERP Engine Scope:** Launch with Google (US) as the default engine; make the parser engine-aware so additional providers can be enabled later without feature flags.
- **Exploration Quota Config:** Default to two successful DOM captures, exposed via environment variable (for example, `AGENT_MIN_EXPLORATION_SOURCES`) for enterprise overrides.
- **Alerting Channel:** Rely on structured JSON logs (including `level` and `type` fields). External monitoring services can watch for `level="ALERT"` entries to trigger PagerDuty/Slack/email without coupling the app to a specific channel.
