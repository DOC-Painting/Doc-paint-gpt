# 🚀 MetaGPT + OpenManus Integration - Quick Start Guide

## 📊 Analysis Summary

**Status:** ✅ Dependencies analyzed, conflicts identified, solution prepared

**Architecture:**
- **MetaGPT**: Core AI agent (production, strict versions)
- **OpenManus**: Research tools add-on (browser automation, web tools)
- **Manus UI**: Web interface (React + FastAPI)

**Key Finding:** 15 dependency version conflicts between MetaGPT and OpenManus were discovered.

**Solution:** Install only OpenManus-specific research tools, keeping MetaGPT dependencies untouched.

---

## ✅ Recommended Installation (HYBRID APPROACH)

### Step 1: Install Hybrid Requirements

Based on analysis, we use a **hybrid approach**:
- **OpenManus versions** for: `beautifulsoup4`, `gymnasium`, `openai`, `websockets` (better web/research features)
- **MetaGPT versions** for: `aiohttp`, `aiofiles`, `boto3`, `loguru` (core compatibility)

```bash
cd /home/thedoc/metagpt
conda activate metagpt

# Install hybrid requirements (resolves all conflicts)
pip install -r requirements_hybrid.txt --force-reinstall
```

**What this does:**
- ✅ Keeps `aiohttp==3.8.6` (MetaGPT - CRITICAL, 3.13.2 has breaking changes)
- ✅ Upgrades to `beautifulsoup4==4.13.5` (OpenManus - better web scraping)
- ✅ Upgrades to `gymnasium==1.1.1` (OpenManus - required for BrowserGym)
- ✅ Upgrades to `openai~=1.66.5` (OpenManus - better Ollama/DeepSeek compatibility)
- ✅ Upgrades to `websockets==15.0.1` (OpenManus - handles frontend WebSocket)
- ✅ Keeps MetaGPT versions for core libraries

**What this installs:**
- ✅ `docker` - Container management
- ✅ `playwright` - Browser automation
- ✅ `browser-use` - AI browser control
- ✅ `browsergym` - RL environment research
- ✅ `crawl4ai` - AI web crawler
- ✅ `fastapi`, `uvicorn`, `sse-starlette` - Web API
- ✅ `mcp` - Model Context Protocol
- ✅ Search engines (Google, Baidu, DuckDuckGo)

### Step 2: Verify Installation

```bash
# Run dependency check script
python verify_dependencies.py

# Should show all green checkmarks
```

### Step 4: Start Services

```bash
# Option A: Full Manus UI System
./start_manus_ui.sh

# Option B: Integrated MetaGPT + OpenManus
./start_integrated_system.sh --mode=integrated
```

---

## 📁 Files Created During Analysis

| File | Purpose |
|------|---------|
| `INTEGRATION_ANALYSIS.md` | Complete dependency analysis |
| `OpenManus/requirements_web.txt` | ✅ Fixed web API requirements |
| `OpenManus/requirements_addon.txt` | ✅ **RECOMMENDED** - OpenManus-only packages |
| `OpenManus/requirements_metagpt_compatible.txt` | Alternative: full compat file |
| `verify_dependencies.py` | Dependency verification script |
| `QUICK_START.md` | This file |

---

## 🎯 Key Files Analyzed

### Configuration
- ✅ `/home/thedoc/metagpt/OpenManus/config/config.toml` - DeepSeek API configured
- ✅ `/home/thedoc/metagpt/OpenManus/app/config.py` - Config loader working
- ✅ `/home/thedoc/metagpt/OpenManus/app/logger.py` - Logging setup correct

### API Server
- ✅ `/home/thedoc/metagpt/OpenManus/app/api_server.py` - FastAPI + SSE + WebSocket
  - Imports: loguru, docker, pydantic, fastapi, sse_starlette ✅
  - Integrates with MetaGPT roles (ProductManager, Architect, Engineer)
  - WebSocket terminal support
  - Human-in-the-loop pause/resume

### Start Scripts
- ✅ `start_manus_ui.sh` - Complete system (Neo4j + Redis + API + Frontend)
- ✅ `start_integrated_system.sh` - Mode selector (integrated/standalone/metagpt)
- ✅ `start_openmanus.sh` - OpenManus standalone

---

## 🔧 Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'loguru'"
**Cause:** Not in MetaGPT conda environment  
**Fix:**
```bash
conda activate metagpt
```

### Issue: "ModuleNotFoundError: No module named 'docker'"
**Cause:** OpenManus addon not installed  
**Fix:**
```bash
pip install -r OpenManus/requirements_addon.txt
```

### Issue: API server fails with import errors
**Cause:** Running from wrong directory  
**Fix:**
```bash
cd /home/thedoc/metagpt/OpenManus
python -m app.api_server
```

### Issue: Version conflicts still showing
**Cause:** Might have installed full OpenManus requirements.txt  
**Fix:** Reinstall MetaGPT to restore correct versions
```bash
conda activate metagpt
pip install -r requirements.txt --force-reinstall
pip install -r OpenManus/requirements_addon.txt
```

---

## 🧪 Test Checklist

After installation, verify:

- [ ] Neo4j running on port 7475
- [ ] Redis running on port 6379  
- [ ] Ollama running on port 11434 (optional for vision)
- [ ] Backend API starts without import errors
- [ ] Frontend UI loads on http://localhost:5173
- [ ] Can submit a prompt and see agent stream
- [ ] Terminal WebSocket connects
- [ ] File editor displays generated code

---

## 📚 Architecture Overview

```
┌─────────────────────────────────────────────┐
│  Manus UI Frontend (React + Vite)          │
│  Port: 5173                                 │
│  - SSE connection to backend                │
│  - Monaco editor for code                   │
│  - xterm.js for terminal                    │
└─────────────────────────────────────────────┘
                     ↓ HTTP/SSE
┌─────────────────────────────────────────────┐
│  FastAPI Backend (api_server.py)            │
│  Port: 8000                                  │
│  - /api/agent-stream (SSE)                  │
│  - /api/terminal-ws (WebSocket)             │
│  - Pause/Resume/Approval endpoints          │
└─────────────────────────────────────────────┘
         ↓                            ↓
┌──────────────────┐      ┌──────────────────────┐
│  MetaGPT Agents  │      │  OpenManus Tools     │
│  - ProductManager│      │  - Browser (Playwright)
│  - Architect     │      │  - Docker containers │
│  - Engineer      │      │  - Web crawler       │
└──────────────────┘      └──────────────────────┘
         ↓                            ↓
┌─────────────────────────────────────────────┐
│  DeepSeek API (deepseek-chat)               │
│  - Code generation                           │
│  - PRD/Architecture/ARD creation             │
└─────────────────────────────────────────────┘
```

---

## 🎉 Success Criteria

System is ready when:

1. ✅ All dependency checks pass
2. ✅ `./start_manus_ui.sh` starts all services
3. ✅ Can visit http://localhost:5173 and see UI
4. ✅ Can submit prompt "Create a simple hello world app"
5. ✅ Agent streams thoughts, creates PRD, generates code
6. ✅ Terminal shows build commands executing
7. ✅ Editor displays generated files

---

## 📞 Next Steps

1. **Install OpenManus add-ons:**
   ```bash
   conda activate metagpt
   pip install -r OpenManus/requirements_addon.txt
   ```

2. **Verify installation:**
   ```bash
   python verify_dependencies.py
   ```

3. **Start the system:**
   ```bash
   ./start_manus_ui.sh
   ```

4. **Test with a simple prompt:**
   - Open http://localhost:5173
   - Enter: "Create a simple Python calculator"
   - Watch the agent design and build it

5. **Review logs if issues:**
   ```bash
   tail -f logs/api_server.log
   tail -f logs/frontend.log
   ```

---

## 📝 Notes

- **Markdown lint warnings**: Non-critical formatting issues in documentation (can be ignored)
- **Environment**: Python 3.11.14 in `metagpt` conda environment
- **API Keys**: DeepSeek API key already configured in `config.toml`
- **Models**: Vision model `qwen3-vl:4b` available via Ollama

For detailed analysis, see: `INTEGRATION_ANALYSIS.md`
