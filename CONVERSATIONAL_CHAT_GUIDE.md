# 💬 Conversational Chat Guide

## Overview

**NEW ENDPOINT: `/api/chat/conversational`** - Natural conversation with tool access, **NO** structured workflow!

---

## 🎯 What's Different?

### **Old: `/api/agent-stream`**
- Triggers design → plan → code workflow
- Generates PRD, Architecture, ARD
- Requires approval gates
- Automatically creates files

### **New: `/api/chat/conversational`**
- Just chat naturally
- No forced workflow
- Model decides when to use tools
- Real-time terminal/browser access

---

## 🚀 Usage

### **SSE Streaming (GET)**
```bash
curl "http://localhost:8002/api/chat/conversational?message=Hey,%20check%20Hacker%20News"
```

**Response Stream:**
```json
{"type": "message_chunk", "content": "Sure! Let me check..."}
{"type": "tool_execution", "tool": "browser", "action": "go_to_url", "url": "https://news.ycombinator.com"}
{"type": "message_chunk", "content": "Here's what's trending:"}
{"type": "message_complete", "content": "..."}
```

### **POST (Non-streaming)**
```bash
curl -X POST http://localhost:8002/api/chat/conversational \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is on Hacker News right now?",
    "conversation_history": [],
    "session_id": "chat-123"
  }'
```

**Response:**
```json
{
  "success": true,
  "response": "Let me check Hacker News for you...",
  "session_id": "chat-123",
  "timestamp": "2025-11-01T12:40:00"
}
```

### **Streaming via POST (JSON body)**

For long conversations with existing history, you can stream via POST:

```bash
curl -X POST http://localhost:8002/api/chat/conversational/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Research the latest AI agent frameworks",
    "conversation_history": [],
    "session_id": "chat-123"
  }'
```

The server responds as a stream of JSON lines, one event per line.

---

## 🛠️ Tool Integration

The model can naturally use tools by including special markers:

### **Terminal Commands**
````markdown
```execute-terminal
curl https://api.github.com/repos/microsoft/vscode
```
````

### **Browser Actions**
````markdown
```execute-browser
{
  "action": "navigate",
  "url": "https://news.ycombinator.com"
}
```
````

---

## 🔔 Event Types You Will See

The conversational stream emits structured events, not just plain text:

- **`message_chunk`** – Partial assistant text as it streams.
- **`message_complete`** – Final natural-language answer for this turn.
- **`tool_execution`** – Preview of a tool the model intends to run (e.g. browser navigation).
- **`tool_result`** – Structured result of a tool call (terminal output, browser summary, etc.).
- **`research_progress`** – Updates about the internal research workflow (planning, exploration, synthesis, performance/security analysis).
- **`evidence_collected`** – Normalized pieces of evidence (SERP metadata, DOM capture, YouTube transcripts, performance/security reports) that feed the research pipeline and Graphiti/Neo4j.
- **`thinking_indicator`** – Start/stop markers around sequential-thinking phases.
- **`thought_rejected`** – When a proposed reasoning step is rejected as duplicate/low value by the guardrail logic.
- **`error`** – Any recoverable/unrecoverable error surfaced to the client.

This means `/api/chat/conversational` is “just chat” from the user’s perspective, but under the hood it can run the full research flow (sequential thinking, SERP + DOM quotas, evidence collection, and telemetry) whenever the message looks like a research query.

---

## 📊 Conversation Examples

### **Example 1: Web Research**
```
User: "What's trending on Hacker News?"
