# Quick Start Guide - MetaGPT + OpenManus Integration

## 🚀 Getting Started

### Step 1: Check System Readiness

```bash
python check_system_ready.py
```

This will verify:
- ✅ Neo4j is running (port 7475)
- ✅ Redis is running (port 6379)
- ✅ Ollama is running with required models
- ✅ Configuration files exist
- ✅ Python packages installed
- ✅ MCP server components available

### Step 2: Start the System

```bash
./start_integrated_system.sh --mode=integrated
```

This will:
- Start/verify Neo4j
- Start/verify Redis
- Activate metagpt conda environment
- Launch the integrated system

### Step 3: Communicate with the System

#### Option A: Interactive CLI

```bash
python communicate.py
```

Available commands:
- `bash <command>` - Execute bash commands
- `browser <instruction>` - Browser automation
- `view <path>` - View file contents
- `create <path> <content>` - Create a file
- `help` - Show help
- `quit` - Exit

#### Option B: Python API

```python
import asyncio
from communicate import IntegratedSystemCommunicator

async def main():
    comm = IntegratedSystemCommunicator()
    await comm.connect()
    
    # Execute bash command
    result = await comm.execute_bash("ls -la")
    print(result)
    
    # Browser automation
    result = await comm.execute_browser(
        "Search for MetaGPT on GitHub and get the star count"
    )
    print(result)
    
    await comm.disconnect()

asyncio.run(main())
```

## 📋 Example Usage

### Execute Bash Commands

```bash
python communicate.py
🤖 > bash ls -la /home/thedoc/metagpt
```

### Browser Automation

```bash
🤖 > browser Go to github.com/geekan/MetaGPT and get the star count
```

### File Operations

```bash
🤖 > view /home/thedoc/metagpt/README.md
🤖 > create /tmp/test.txt Hello World!
```

## 🔧 Troubleshooting

### System Not Ready

If `check_system_ready.py` fails:

1. **Neo4j not running:**
   ```bash
   ~/neo4j-community-5.26.5/bin/neo4j start
   ```

2. **Redis not running:**
   ```bash
   redis-server --daemonize yes
   ```

3. **Ollama models missing:**
   ```bash
   ollama pull qwen3-vl:4b
   ollama pull nomic-embed-text:v1.5
   ```

4. **Python packages missing:**
   ```bash
   conda activate metagpt
   pip install -r requirements.txt
   ```

### Connection Issues

If `communicate.py` can't connect:

1. Ensure services are running:
   ```bash
   python check_system_ready.py
   ```

2. Check MCP server logs in the terminal

3. Verify OpenManus config:
   ```bash
   cat OpenManus/config/config.toml
   ```

## 🎯 What's Working

- ✅ MCP connection to OpenManus
- ✅ 4 tools available: bash, browser_use, str_replace_editor, terminate
- ✅ Daytona sandbox configured
- ✅ Vision model support (qwen3-vl:4b)
- ✅ Proper timeout configuration
- ✅ Image + text prompt formatting

## 📚 Next Steps

1. **Test the tools** - Try bash, browser, and file operations
2. **Build MetaGPT Actions** - Wrap MCP tools in MetaGPT Actions
3. **Create workflows** - Combine tools for complex tasks
4. **Add vision capabilities** - Test image understanding with qwen3-vl:4b

## 🆘 Need Help?

- Check logs in terminal output
- Run `python check_system_ready.py` to diagnose issues
- Review configuration files:
  - `/home/thedoc/metagpt/config/config2.yaml` (MetaGPT)
  - `/home/thedoc/metagpt/OpenManus/config/config.toml` (OpenManus)
