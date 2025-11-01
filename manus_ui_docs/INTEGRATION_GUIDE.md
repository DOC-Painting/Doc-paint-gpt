# MetaGPT + OpenManus Integration Guide

## 🎯 Overview

This integration allows **MetaGPT** to orchestrate and use **OpenManus** for web automation, browser tasks, and data extraction. Both systems run in the same `metagpt` conda environment and share infrastructure.

---

## 🏗️ Architecture

```
MetaGPT (Orchestrator)
    ↓
    ├─→ OpenManus (Web Automation Agent)
    ├─→ Neo4j (Knowledge Graph)
    ├─→ Redis (Caching)
    ├─→ ChromaDB (Vector Storage)
    ├─→ Ollama (Embeddings + Vision)
    └─→ DeepSeek (Reasoning LLM)
```

### Components:

1. **MetaGPT**: Multi-agent framework for software development
2. **OpenManus**: Browser automation and web interaction agent
3. **Neo4j**: Graph database for persistent memory
4. **Redis**: Distributed caching
5. **ChromaDB**: Vector embeddings storage
6. **Ollama**: Local embeddings (nomic-embed-text) + vision (gemma3:27b-it-qat)
7. **DeepSeek**: Cloud LLM for reasoning tasks

---

## 🚀 Quick Start

### One-Command Start:

```bash
cd /home/thedoc/metagpt
./start_integrated_system.sh
```

This script will:
1. ✅ Clean up any existing processes on ports 7474, 7687, 7475, 6379
2. ✅ Stop and restart Neo4j
3. ✅ Stop and restart Redis
4. ✅ Kill any running OpenManus/MetaGPT Python processes
5. ✅ Check Ollama and required models
6. ✅ Activate the `metagpt` conda environment
7. ✅ Present a menu to choose your mode

### Available Modes:

1. **MetaGPT with OpenManus Integration** - MetaGPT orchestrates OpenManus
2. **OpenManus Standalone** - Run OpenManus directly
3. **OpenManus MCP Mode** - OpenManus with Model Context Protocol
4. **OpenManus Multi-Agent Flow** - Experimental multi-agent mode
5. **MetaGPT Standard** - Traditional MetaGPT software company

---

## 📝 Usage Examples

### Example 1: MetaGPT Using OpenManus for Web Tasks

```python
from metagpt_openmanus_integration import use_openmanus
import asyncio

async def main():
    # MetaGPT asks OpenManus to search and extract data
    result = await use_openmanus(
        "Search for 'AI agent frameworks' and summarize the top 3 results"
    )
    print(result)

asyncio.run(main())
```

### Example 2: Browser Automation via MetaGPT

```python
from metagpt_openmanus_integration import BrowserAutomationAction
import asyncio

async def main():
    browser = BrowserAutomationAction()
    result = await browser.run(
        task="navigate to GitHub trending page and get top 5 Python repos",
        url="https://github.com/trending"
    )
    print(result)

asyncio.run(main())
```

### Example 3: Web Automation Role

```python
from metagpt_openmanus_integration import WebAutomationRole
from metagpt.team import Team
import asyncio

async def main():
    # Create a team with web automation capabilities
    web_expert = WebAutomationRole()
    team = Team()
    team.hire([web_expert])
    
    # Assign a complex web task
    task = """
    1. Search for the latest AI research papers on arXiv
    2. Visit the top 5 papers
    3. Extract titles, authors, and abstracts
    4. Create a summary report
    """
    
    result = await team.run(task)
    print(result)

asyncio.run(main())
```

---

## 🔧 Configuration

### MetaGPT Config: `/home/thedoc/metagpt/config/config2.yaml`

```yaml
llm:
  api_type: "openai"
  model: "deepseek-reasoner"
  base_url: "https://api.deepseek.com/v1"
  api_key: "sk-a1911bb9d4304b23ae662068941168c1"

embedding:
  api_type: "ollama"
  model: "nomic-embed-text:v1.5"
  base_url: "http://localhost:11434/v1"
  dimensions: 768

neo4j:
  uri: "bolt://localhost:7687"
  username: "neo4j"
  password: "BumBleBtuna1011*"

redis:
  host: "localhost"
  port: 6379
```

### OpenManus Config: `/home/thedoc/metagpt/OpenManus/config/config.toml`

```toml
[llm]
model = "deepseek-reasoner"
base_url = "https://api.deepseek.com/v1"
api_key = "sk-a1911bb9d4304b23ae662068941168c1"

[llm.vision]
api_type = 'ollama'
model = "gemma3:27b-it-qat"
base_url = "http://localhost:11434/v1"

[browser]
headless = false
chrome_instance_path = "/usr/bin/google-chrome"

[search]
engine = "DuckDuckGo"
```

---

## 🛠️ Manual Service Management

### Start Services Individually:

```bash
# Start Neo4j
/home/thedoc/neo4j-community-5.26.5/bin/neo4j start

# Start Redis
redis-server --daemonize yes

# Check Ollama (should already be running)
curl http://localhost:11434/api/tags
```

### Stop Services:

```bash
# Stop Neo4j
/home/thedoc/neo4j-community-5.26.5/bin/neo4j stop

# Stop Redis
redis-cli shutdown

# Kill processes on specific ports
lsof -ti:7687 | xargs kill -9  # Neo4j
lsof -ti:6379 | xargs kill -9  # Redis
```

### Check Service Status:

```bash
# Neo4j
/home/thedoc/neo4j-community-5.26.5/bin/neo4j status

# Redis
redis-cli ping

# Ollama
ollama list
```

---

## 📊 Service Ports

| Service | Port(s) | URL |
|---------|---------|-----|
| Neo4j Browser | 7475 | http://localhost:7475 |
| Neo4j Bolt | 7687 | bolt://localhost:7687 |
| Redis | 6379 | localhost:6379 |
| Ollama | 11434 | http://localhost:11434 |

---

## 🐛 Troubleshooting

### Issue: Port Already in Use

```bash
# Find and kill process on port
lsof -ti:7687 | xargs kill -9

# Or use the start script which does this automatically
./start_integrated_system.sh
```

### Issue: Neo4j Won't Start

```bash
# Check logs
tail -f /home/thedoc/neo4j-community-5.26.5/logs/neo4j.log

# Force stop and restart
/home/thedoc/neo4j-community-5.26.5/bin/neo4j stop
sleep 3
/home/thedoc/neo4j-community-5.26.5/bin/neo4j start
```

### Issue: Ollama Model Not Found

```bash
# Pull required models
ollama pull nomic-embed-text:v1.5
ollama pull gemma3:27b-it-qat

# Verify
ollama list
```

### Issue: Conda Environment Not Activated

```bash
# Activate manually
conda activate metagpt

# Verify
which python  # Should show: /home/thedoc/miniconda3/envs/metagpt/bin/python
```

---

## 🎓 Integration API Reference

### OpenManusAction

Execute any instruction through OpenManus:

```python
from metagpt_openmanus_integration import OpenManusAction

action = OpenManusAction()
result = await action.run("Your instruction here")
```

### BrowserAutomationAction

Specialized browser automation:

```python
from metagpt_openmanus_integration import BrowserAutomationAction

browser = BrowserAutomationAction()
result = await browser.run(
    task="what to do",
    url="starting URL (optional)"
)
```

### WebSearchAction

Web search capabilities:

```python
from metagpt_openmanus_integration import WebSearchAction

search = WebSearchAction()
result = await search.run("search query")
```

### DataExtractionAction

Extract data from websites:

```python
from metagpt_openmanus_integration import DataExtractionAction

extractor = DataExtractionAction()
result = await extractor.run(
    url="https://example.com",
    data_description="what data to extract"
)
```

### WebAutomationRole

Complete MetaGPT role with web automation:

```python
from metagpt_openmanus_integration import WebAutomationRole
from metagpt.team import Team

role = WebAutomationRole()
team = Team()
team.hire([role])

result = await team.run("Complex web automation task")
```

---

## 📦 File Structure

```
/home/thedoc/metagpt/
├── config/
│   └── config2.yaml                    # MetaGPT configuration
├── OpenManus/
│   ├── config/
│   │   └── config.toml                 # OpenManus configuration
│   ├── main.py                         # OpenManus standalone entry
│   ├── run_mcp.py                      # MCP mode
│   └── run_flow.py                     # Multi-agent mode
├── metagpt_openmanus_integration.py    # Integration code
├── start_integrated_system.sh          # Main startup script
├── INTEGRATION_GUIDE.md                # This file
└── INSTALLATION_COMPLETE.md            # Installation summary
```

---

## ✅ Pre-flight Checklist

Before running, ensure:

- [ ] Neo4j installed at `/home/thedoc/neo4j-community-5.26.5/`
- [ ] Redis installed and accessible
- [ ] Ollama running with models: `nomic-embed-text:v1.5`, `gemma3:27b-it-qat`
- [ ] Conda environment `metagpt` exists and activated
- [ ] DeepSeek API key configured in both configs
- [ ] Chrome/Chromium installed at `/usr/bin/google-chrome`
- [ ] Playwright browsers installed: `playwright install`

---

## 🎉 Success Indicators

When everything is working:

✅ Neo4j accessible at http://localhost:7475  
✅ Redis responds to `redis-cli ping` with `PONG`  
✅ Ollama shows both models in `ollama list`  
✅ Python imports work: `from metagpt_openmanus_integration import *`  
✅ Start script runs without errors  

---

## 📚 Additional Resources

- **MetaGPT Docs**: https://docs.deepwisdom.ai/
- **OpenManus Repo**: https://github.com/FoundationAgents/OpenManus
- **Neo4j Docs**: https://neo4j.com/docs/
- **Ollama Models**: https://ollama.com/library

---

**Last Updated**: October 31, 2025  
**Environment**: metagpt conda env (Python 3.11)  
**Status**: ✅ Fully Operational
