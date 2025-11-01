# Quick Start Guide

## 🚀 Starting the System

### Basic Usage (Interactive Menu)

```bash
cd /home/thedoc/metagpt
./start_integrated_system.sh
```

This will show an interactive menu to choose your mode.

---

## 🎯 Flag-Based Usage

### Command-Line Flags

```bash
./start_integrated_system.sh [OPTIONS]
```

**Available Flags:**

| Flag | Description | Values |
|------|-------------|--------|
| `--mode=<mode>` | Specify run mode | `integrated`, `standalone`, `mcp`, `flow`, `metagpt` |
| `--openmanus=<type>` | OpenManus mode (for standalone) | `single`, `mcp`, `flow` |
| `--no-cleanup` | Skip process cleanup | (no value needed) |
| `--help` or `-h` | Show help message | (no value needed) |

---

## 📝 Examples

### 1. MetaGPT with OpenManus Integration (Default)

```bash
./start_integrated_system.sh --mode=integrated
```

MetaGPT orchestrates OpenManus for web automation tasks.

### 2. OpenManus Standalone (Single Agent)

```bash
./start_integrated_system.sh --mode=standalone --openmanus=single
```

Run OpenManus directly in single-agent mode.

### 3. OpenManus MCP Mode

```bash
./start_integrated_system.sh --mode=mcp
```

or

```bash
./start_integrated_system.sh --mode=standalone --openmanus=mcp
```

Run OpenManus with Model Context Protocol tools.

### 4. OpenManus Multi-Agent Flow

```bash
./start_integrated_system.sh --mode=flow
```

or

```bash
./start_integrated_system.sh --mode=standalone --openmanus=flow
```

Run OpenManus in experimental multi-agent mode.

### 5. MetaGPT Standard (Software Company)

```bash
./start_integrated_system.sh --mode=metagpt
```

Run traditional MetaGPT software company mode.

### 6. Skip Cleanup (Keep Existing Processes)

```bash
./start_integrated_system.sh --mode=integrated --no-cleanup
```

Start without killing existing Neo4j/Redis processes.

---

## 🔄 What the Script Does

### 1. Cleanup Phase (unless `--no-cleanup`)

- ✅ Stops Neo4j gracefully
- ✅ Stops Redis gracefully
- ✅ Kills processes on ports: 7474, 7687, 7475, 6379
- ✅ Kills any running OpenManus/MetaGPT Python processes

### 2. Service Startup

- ✅ Starts Neo4j (port 7687, browser 7475)
- ✅ Starts Redis (port 6379)
- ✅ Checks Ollama (port 11434)
- ✅ Verifies models: `nomic-embed-text:v1.5`, `gemma3:27b-it-qat`

### 3. Environment

- ✅ Activates `metagpt` conda environment
- ✅ Verifies configuration files

### 4. Launch

- ✅ Runs selected mode

---

## 🎮 Mode Descriptions

### `integrated` - MetaGPT + OpenManus

**Best for:** Complex tasks requiring both software development and web automation

**What it does:**
- MetaGPT acts as orchestrator
- OpenManus handles web/browser tasks
- Full access to Neo4j, Redis, ChromaDB
- Uses DeepSeek for reasoning + Ollama for vision

**Example tasks:**
- "Build a web scraper and create a dashboard"
- "Research competitors and generate a report"
- "Automate data collection and analysis"

### `standalone` - OpenManus Only

**Best for:** Pure web automation and browser tasks

**What it does:**
- Runs OpenManus directly
- Choose sub-mode: `single`, `mcp`, or `flow`
- Faster startup, focused on web tasks

**Example tasks:**
- "Search for AI news and summarize"
- "Extract data from this website"
- "Automate form filling"

### `mcp` - Model Context Protocol

**Best for:** Using OpenManus with MCP tools

**What it does:**
- OpenManus with MCP tool integration
- Extended capabilities via MCP servers

### `flow` - Multi-Agent Flow (⚠️ Not Recommended)

**Note:** MetaGPT already provides superior multi-agent orchestration. This mode is redundant when using the integrated setup.

**What it does:**
- Multiple OpenManus agents collaborate
- Data analysis agent available
- **Experimental/unstable mode**

**Better alternative:** Use `--mode=integrated` where MetaGPT orchestrates OpenManus

### `metagpt` - Standard MetaGPT

**Best for:** Traditional software development

**What it does:**
- Classic MetaGPT software company
- No OpenManus integration
- Pure code generation

---

## 🛠️ Troubleshooting

### Script Won't Start

```bash
# Make executable
chmod +x start_integrated_system.sh

# Check syntax
bash -n start_integrated_system.sh
```

### Services Won't Stop

```bash
# Force kill everything
./start_integrated_system.sh  # Let it do cleanup
# Or manually:
pkill -9 -f neo4j
pkill -9 -f redis
```

### Wrong Conda Environment

```bash
# Manually activate
conda activate metagpt
./start_integrated_system.sh --no-cleanup
```

### Port Already in Use

```bash
# Let the script clean up
./start_integrated_system.sh
# It will kill processes on required ports
```

---

## 📊 Quick Reference

### Most Common Commands

```bash
# Interactive mode (easiest)
./start_integrated_system.sh

# MetaGPT with OpenManus (recommended)
./start_integrated_system.sh --mode=integrated

# Just OpenManus
./start_integrated_system.sh --mode=standalone

# OpenManus MCP
./start_integrated_system.sh --mode=mcp

# Skip cleanup (faster restart)
./start_integrated_system.sh --mode=integrated --no-cleanup

# Help
./start_integrated_system.sh --help
```

### Service URLs

- **Neo4j Browser**: <http://localhost:7475>
- **Neo4j Bolt**: bolt://localhost:7687
- **Redis**: localhost:6379
- **Ollama**: <http://localhost:11434>

### Configuration Files

- **MetaGPT**: `/home/thedoc/metagpt/config/config2.yaml`
- **OpenManus**: `/home/thedoc/metagpt/OpenManus/config/config.toml`

---

## 🎯 Recommended Workflow

1. **First Time:**
   ```bash
   ./start_integrated_system.sh
   # Choose mode interactively
   ```

2. **Development:**
   ```bash
   ./start_integrated_system.sh --mode=integrated --no-cleanup
   # Faster restarts, keeps services running
   ```

3. **Clean Start:**
   ```bash
   ./start_integrated_system.sh --mode=integrated
   # Full cleanup and restart
   ```

4. **Quick Test:**
   ```bash
   ./start_integrated_system.sh --mode=standalone --openmanus=single
   # Just OpenManus, no MetaGPT overhead
   ```

---

**Last Updated**: October 31, 2025  
**Version**: 1.0  
**Environment**: metagpt conda env
