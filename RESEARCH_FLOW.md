# Research Flow Enforcement Plan

## Objective

Guarantee that every research conversation follows the full "Plan → SERP triage → multi-source deep dive → synthesis" loop while retaining the existing screenshot/vision overlay experience. This ensures responses are evidence-based, cross-verified across at least two independent sources, and less prone to hallucination.

## Existing Screenshot & Vision Pipeline

- Navigation, click, and screenshot actions refresh the Rango overlay, capture the viewport, and run qwen3-vl analysis.
- Each action already returns:
  - `vision_analysis`
  - `screenshot_path`
  - `rango_hints`
  - `page_metrics`
- The new automation layers will add structured DOM/text alongside these visual insights so that every deep dive yields both layout context and machine-readable content. Vision analysis should be cross-referenced with DOM output to flag discrepancies (for example, OCR misreads versus actual text).

## Functional Requirements

### 1. SERP Harvest (Top N = 5)

- Automatically parse the SERP DOM after a successful `web_search`.
- Extract the top five `{title, url, snippet}` entries (default **N = 5**), prioritising organic results and skipping ads or featured snippets unless explicitly relevant.
- Attach the structured list to the tool result and store it as an observation.
- Emit a system reminder referencing the list so the LLM chooses concrete URLs for follow-up, including simple relevance scores (for example, keyword overlap) to guide selection.
- Log the harvest and stream a concise update (for example, "Parsed 5 SERP results for query X"). If parsing fails because of layout changes, fall back to vision analysis and emit a warning log entry.

### 2. Automatic DOM Capture (500 KB Cap)

- On every successful `navigate`, `go_to_url`, or `click_element`, auto-run DOM extraction via an internal helper.
- Truncate combined text/HTML payloads to the first 500 KB to prevent oversized contexts. Use content-aware truncation (for example, prefer main article containers, apply gzip compression when useful, and set a `truncated` flag when limits are hit).
- Merge DOM/text metadata with the screenshot, vision summary, Rango hints, and page metrics in the tool result, tagging each package with the source URL and timestamp for traceability.
- Stream a short status message such as "Captured DOM from the current page, 42 KB; screenshot + vision ready".
- Record capture size and status in `/tmp/manus_backend.log`. On failure (for example, heavy client-side rendering), retry once with `page.evaluate`; if still unsuccessful, fall back to vision-only data and log the root cause.

### 3. Enforced Exploration Quota (≥2 Successful DOM Captures)

- Track distinct non-SERP pages that produced successful DOM captures, counting only unique domains/URLs and ignoring redirects or duplicates.
- If fewer than two successes are recorded after a search, inject a blocking system directive ordering another SERP result to be opened. Allow power users to override via a command such as `/skip_quota`, recording the override in logs for auditing.
- Retry DOM extraction once upon failure; if it fails again, log the error and prompt the agent to pick another result. After three consecutive failures, escalate via an alert and default to the available vision data.

### 4. Synthesis Trigger

- After the exploration quota is met, emit a system summary enumerating gathered sources (SERP entries + DOM captures) along with a structured comparison prompt that highlights agreements, contradictions, and gaps.
- Instruct the LLM to compare external findings with the user's target page before the final response, requiring explicit citations (for example, markdown footnotes).
- Ensure the final assistant message references the gathered evidence. When conflicts lead to low confidence, loop back with a refined query for another exploration cycle.

### 5. Observability & UX

- Log all automatic SERP/DOM actions (timestamp, payload size, status, and error category) in `/tmp/manus_backend.log`, and track metrics such as success rate and average latency for review.
- Keep chat updates concise to coexist with the vision stream, adding SSE-driven progress indicators to signal ongoing work.
- Preserve the "Jump to latest" control for long transcripts and add a collapsible "Research Summary" section in the UI to present harvested sources succinctly.

## Non-Functional Requirements

- The augmented loop (SERP parsing + two DOM captures + existing screenshot analysis) must remain within current latency targets (goal: under five seconds per action) and may parallelise DOM extraction with screenshot capture where feasible.
- Structured payloads must stay within DeepSeek's context limits after truncation, with automatic summarisation of older observations when token usage nears limits.

## Constraints / Out of Scope

- No changes to Rango overlay heuristics or screenshot styling.
- No frontend layout updates beyond existing scroll/jump affordances.
- Broader agent planning outside research sessions is excluded, and integrating external APIs during dives remains out of scope unless a query explicitly demands it.

## Implementation Milestones

1. Build SERP parser helper and auto-invoke post `web_search`, validating against multiple engines (Google, Bing) for robustness.
2. Implement auto DOM capture (with 500 KB cap) in navigation/click helpers and merge with screenshot data, unit-testing truncation and compression logic.
3. Add exploration quota tracking and synthesis gating logic, covering failure scenarios in integration tests.
4. Extend logging/SSE summaries and regression test the full research flow, then run A/B analysis (for example, user feedback) to measure improvement.
5. Post-launch: review metrics weekly to tune quotas, truncation limits, or fallback strategies.
