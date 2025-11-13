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
{"type": "tool_execution", "tool": "browser", "action": {"url": "https://news.ycombinator.com"}}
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

## 📊 Conversation Examples

### **Example 1: Web Research**
```
User: "What's trending on Hacker News?"
