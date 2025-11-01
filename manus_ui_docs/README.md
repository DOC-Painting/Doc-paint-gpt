# Manus AI - Complete Documentation

**Single Source of Truth for Manus AI Frontend & Backend**

This folder contains all documentation for the Manus AI system - a production-ready AI coding assistant with MetaGPT design pipeline and OpenManus execution.

---

## 📚 Documentation Index

### 🚀 Quick Start
- **[Quick Start Guide](../START_GUIDE.md)** - Get up and running in 5 minutes
- **[Installation](../INSTALLATION_COMPLETE.md)** - Complete installation instructions

### 🏗️ Architecture & Design
- **[Backend Architecture](./BACKEND_ARCHITECTURE.md)** - Complete backend design with SSE streaming
- **[Integration Guide](./INTEGRATION_GUIDE.md)** - MetaGPT + OpenManus integration
- **[MCP Architecture](../MCP_ARCHITECTURE.md)** - Model Context Protocol integration

### ✅ Current Status
- **[TODO Progress](./TODO_PROGRESS.md)** - Current implementation status (60% complete)
- **[Approval System](./APPROVAL_SYSTEM_COMPLETE.md)** - Human-in-the-loop approval gates (COMPLETE)

### 🎨 Frontend UI
- **[UI Summary](./UI_SUMMARY.md)** - Frontend architecture overview
- **[UI Complete](./UI_COMPLETE.md)** - Completed UI features
- **[UI Interactive](./UI_INTERACTIVE.md)** - Interactive features guide
- **[UI Production](./UI_PRODUCTION.md)** - Production deployment guide
- **[Build Guide](./BUILD_GUIDE.md)** - Frontend build instructions

### 🔧 Development
- **[Logging Guide](./LOGGING_GUIDE.md)** - Comprehensive logging system

---

## 🎯 System Overview

### What is Manus AI?

Manus AI is a **production-ready AI coding assistant** that combines:
- **MetaGPT Design Pipeline** - Professional PRD, Architecture, and ARD generation
- **OpenManus Execution** - Real code execution in Daytona/Docker sandbox
- **Human-in-the-Loop** - Approval gates at every phase
- **Live UI** - Real-time terminal, editor, and file tree

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Manus AI System                         │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────────┐         ┌──────────────────┐          │
│  │   Frontend UI    │◄───────►│  Backend API     │          │
│  │   (React)        │   SSE   │  (FastAPI)       │          │
│  └──────────────────┘         └──────────────────┘          │
│         │                              │                     │
│         │                              ▼                     │
│         │                    ┌──────────────────┐           │
│         │                    │  MetaGPT Design  │           │
│         │                    │  ├─ PRD          │           │
│         │                    │  ├─ Architecture │           │
│         │                    │  └─ ARD          │           │
│         │                    └──────────────────┘           │
│         │                              │                     │
│         │                              ▼                     │
│         │                    ┌──────────────────┐           │
│         └───────────────────►│ OpenManus Build  │           │
│                               │ (SandboxManus)   │           │
│                               └──────────────────┘           │
│                                       │                      │
│                                       ▼                      │
│                               ┌──────────────────┐           │
│                               │ Daytona Sandbox  │           │
│                               │ (Kali Linux)     │           │
│                               └──────────────────┘           │
└─────────────────────────────────────────────────────────────┘
```

### Key Features

#### ✅ Completed
- **MetaGPT Professional Prompts** - Production-grade PRD, Architecture, ARD generation
- **Human-in-the-Loop Approval** - Three approval gates (PRD, Architecture, ARD)
- **Real-time Streaming** - SSE-based event streaming
- **Live File Tree** - Language-specific icons, real-time updates
- **Terminal Output** - Kali Linux styled terminal with xterm.js
- **Monaco Editor** - Syntax highlighting for all languages
- **SandboxManus Agent** - Daytona sandbox integration with full tool suite

#### 🔄 In Progress
- **Build Phase Integration** - Using SandboxManus tools for execution
- **End-to-End Testing** - Complete workflow validation

#### 📋 Planned
- **Docker Sandbox Option** - Local alternative to Daytona
- **Multi-language Support** - Python, JavaScript, Go, Java, etc.

---

## 🚦 Current Status: 60% Complete

### Phase 1: Design Pipeline ✅ COMPLETE
- ✅ PRD Generation with Product Manager prompts
- ✅ Architecture Design with Architect prompts
- ✅ ARD Creation with Engineer prompts
- ✅ All three approval gates working
- ✅ Backend-frontend approval communication

### Phase 2: Build Pipeline ⚠️ IN PROGRESS
- ✅ SandboxManus agent initialized
- ✅ Daytona sandbox integration
- ⚠️ File generation with agent tools (needs integration)
- ⚠️ Command execution in sandbox (needs integration)
- ⚠️ Real-time output streaming (needs testing)

### Phase 3: Testing & Deployment 📋 TODO
- 📋 End-to-end workflow testing
- 📋 Docker sandbox option
- 📋 Production deployment guide

---

## 🛠️ Tech Stack

### Frontend
- **React 18** - UI framework
- **Vite** - Build tool
- **TailwindCSS** - Styling
- **Monaco Editor** - Code editor
- **xterm.js** - Terminal emulator
- **Lucide React** - Icons

### Backend
- **FastAPI** - API framework
- **SSE (Server-Sent Events)** - Real-time streaming
- **MetaGPT** - Design pipeline
- **OpenManus** - Execution engine
- **Daytona** - Cloud sandbox
- **Docker** - Local sandbox option

### AI Models
- **DeepSeek** - Code generation
- **Qwen3-Embedding** - Vector embeddings
- **Ollama** - Local LLM option

---

## 📖 Quick Navigation

### For Developers
1. Start with [Backend Architecture](./BACKEND_ARCHITECTURE.md)
2. Review [TODO Progress](./TODO_PROGRESS.md)
3. Check [Approval System](./APPROVAL_SYSTEM_COMPLETE.md)
4. Follow [Build Guide](./BUILD_GUIDE.md)

### For Users
1. Read [Quick Start Guide](../START_GUIDE.md)
2. Follow [Installation](../INSTALLATION_COMPLETE.md)
3. Review [UI Summary](./UI_SUMMARY.md)

### For Contributors
1. Check [TODO Progress](./TODO_PROGRESS.md) for open tasks
2. Review [Logging Guide](./LOGGING_GUIDE.md) for debugging
3. Follow [Integration Guide](./INTEGRATION_GUIDE.md)

---

## 🔗 Key Files

### Backend
- `/home/thedoc/metagpt/OpenManus/app/api_server.py` - Main API server
- `/home/thedoc/metagpt/OpenManus/app/agent/sandbox_agent.py` - SandboxManus agent
- `/home/thedoc/metagpt/metagpt/prompts/di/` - MetaGPT prompts

### Frontend
- `/home/thedoc/metagpt/manus_ui_frontend/src/App.jsx` - Main app
- `/home/thedoc/metagpt/manus_ui_frontend/src/hooks/useAgentStream.js` - SSE hook
- `/home/thedoc/metagpt/manus_ui_frontend/src/components/` - UI components

---

## 🎯 Next Steps

1. **Complete Build Phase Integration** (1-2 hours)
   - Use SandboxManus tools instead of direct DeepSeek calls
   - Execute commands through SandboxShellTool
   - Save files through SandboxFilesTool

2. **End-to-End Testing** (30 minutes)
   - Test complete workflow from prompt to deployment
   - Verify all approval gates
   - Test file generation and terminal output

3. **Docker Sandbox Option** (1-2 hours)
   - Add DockerSandbox as alternative to Daytona
   - Configuration option for sandbox type

---

## 📞 Support

For issues or questions:
1. Check [TODO Progress](./TODO_PROGRESS.md) for known issues
2. Review [Logging Guide](./LOGGING_GUIDE.md) for debugging
3. Check backend logs in `/home/thedoc/metagpt/OpenManus/logs/`

---

**Last Updated:** 2025-10-31 1:02 PM  
**Status:** 60% Complete, On Track  
**Version:** 0.6.0-alpha
