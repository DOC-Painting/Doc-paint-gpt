#!/bin/bash
# Start MetaGPT with OpenManus Integration
# One-stop script to start all services and run MetaGPT with OpenManus capabilities
#
# Usage:
#   ./start_integrated_system.sh [OPTIONS]
#
# Options:
#   --mode=<mode>         Specify mode: integrated, standalone, mcp, metagpt
#   --openmanus=<type>    OpenManus mode: single, mcp (default: mcp)
#   --no-cleanup          Skip process cleanup
#   --help                Show this help message
#
# Examples:
#   ./start_integrated_system.sh --mode=integrated
#   ./start_integrated_system.sh --mode=standalone
#   ./start_integrated_system.sh --mode=mcp

set -e

# Parse command line arguments
MODE=""
OPENMANUS_MODE="mcp"  # Default to MCP mode for better tool integration
SKIP_CLEANUP=false

for arg in "$@"; do
    case $arg in
        --mode=*)
            MODE="${arg#*=}"
            shift
            ;;
        --openmanus=*)
            OPENMANUS_MODE="${arg#*=}"
            shift
            ;;
        --no-cleanup)
            SKIP_CLEANUP=true
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --mode=<mode>         Mode: integrated, standalone, mcp, metagpt"
            echo "  --openmanus=<type>    OpenManus mode: single, mcp (default: mcp)"
            echo "  --no-cleanup          Skip process cleanup"
            echo "  --help                Show this help"
            echo ""
            echo "Examples:"
            echo "  $0 --mode=integrated    # MetaGPT orchestrates OpenManus (recommended)"
            echo "  $0 --mode=standalone    # OpenManus MCP mode only"
            echo "  $0 --mode=mcp           # Same as standalone"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

echo "🚀 Starting MetaGPT + OpenManus Integrated System"
echo "=================================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

# Change to metagpt directory
cd "$(dirname "$0")"

# 0. Clean up existing processes (unless --no-cleanup flag is set)
if [ "$SKIP_CLEANUP" = false ]; then
    echo -e "${BLUE}🧹 Cleaning up existing processes...${NC}"
    echo ""

    # Stop Neo4j if running
    if /home/thedoc/neo4j-community-5.26.5/bin/neo4j status | grep -q "is running"; then
        echo -e "${YELLOW}Stopping existing Neo4j...${NC}"
        /home/thedoc/neo4j-community-5.26.5/bin/neo4j stop
        sleep 2
        echo -e "${GREEN}✅ Neo4j stopped${NC}"
    fi

    # Stop Redis if running
    if redis-cli ping 2>/dev/null | grep -q "PONG"; then
        echo -e "${YELLOW}Stopping existing Redis...${NC}"
        redis-cli shutdown 2>/dev/null || true
        sleep 1
        echo -e "${GREEN}✅ Redis stopped${NC}"
    fi

    # Kill any processes on Neo4j ports (7474, 7687, 7475)
    for port in 7474 7687 7475; do
        pid=$(lsof -ti:$port 2>/dev/null || true)
        if [ ! -z "$pid" ]; then
            echo -e "${YELLOW}Killing process on port $port (PID: $pid)${NC}"
            kill -9 $pid 2>/dev/null || true
        fi
    done

    # Kill any processes on Redis port (6379)
    pid=$(lsof -ti:6379 2>/dev/null || true)
    if [ ! -z "$pid" ]; then
        echo -e "${YELLOW}Killing process on port 6379 (PID: $pid)${NC}"
        kill -9 $pid 2>/dev/null || true
    fi

    # Kill any OpenManus/MetaGPT Python processes
    pkill -f "main.py" 2>/dev/null || true
    pkill -f "run_mcp.py" 2>/dev/null || true
    pkill -f "run_flow.py" 2>/dev/null || true
    pkill -f "metagpt_openmanus_integration.py" 2>/dev/null || true

    echo -e "${GREEN}✅ Cleanup complete${NC}"
    echo ""
else
    echo -e "${YELLOW}⏭️  Skipping cleanup (--no-cleanup flag set)${NC}"
    echo ""
fi

# 1. Start Neo4j
echo -e "${YELLOW}Starting Neo4j...${NC}"
if /home/thedoc/neo4j-community-5.26.5/bin/neo4j status | grep -q "is running"; then
    echo -e "${GREEN}✅ Neo4j already running${NC}"
else
    /home/thedoc/neo4j-community-5.26.5/bin/neo4j start
    echo -e "${GREEN}✅ Neo4j started${NC}"
fi
echo ""

# 2. Start Redis
echo -e "${YELLOW}Starting Redis...${NC}"
if redis-cli ping 2>/dev/null | grep -q "PONG"; then
    echo -e "${GREEN}✅ Redis already running${NC}"
else
    redis-server --daemonize yes
    sleep 1
    echo -e "${GREEN}✅ Redis started${NC}"
fi
echo ""

# 3. Check Ollama
echo -e "${YELLOW}Checking Ollama...${NC}"
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Ollama is running${NC}"
    
    # Check for required models
    if ollama list | grep -q "nomic-embed-text:v1.5"; then
        echo -e "${GREEN}  ✅ nomic-embed-text:v1.5 available${NC}"
    else
        echo -e "${YELLOW}  ⚠️  Pulling nomic-embed-text:v1.5...${NC}"
        ollama pull nomic-embed-text:v1.5
    fi
    
    if ollama list | grep -q "gemma3:27b-it-qat"; then
        echo -e "${GREEN}  ✅ gemma3:27b-it-qat available${NC}"
    else
        echo -e "${YELLOW}  ⚠️  gemma3:27b-it-qat not found${NC}"
        echo -e "${YELLOW}     Pull with: ollama pull gemma3:27b-it-qat${NC}"
    fi
else
    echo -e "${RED}❌ Ollama not running!${NC}"
    echo -e "${YELLOW}   Start with: ollama serve${NC}"
    echo -e "${YELLOW}   System will work but vision features will be limited${NC}"
fi
echo ""

# 4. Activate conda environment
echo -e "${YELLOW}Activating metagpt environment...${NC}"
eval "$(conda shell.bash hook)"
conda activate metagpt
echo -e "${GREEN}✅ Environment activated${NC}"
echo ""

# 5. Service summary
echo "=================================================="
echo "  📊 Service Status"
echo "=================================================="
echo ""
echo "  Neo4j:     http://localhost:7475"
echo "  Redis:     localhost:6379"  
echo "  Ollama:    http://localhost:11434"
echo ""
echo "  Config:    /home/thedoc/metagpt/config/config2.yaml"
echo "  OpenManus: /home/thedoc/metagpt/OpenManus/"
echo ""

# 6. Choose mode (interactive if not specified via flag)
if [ -z "$MODE" ]; then
    echo "=================================================="
    echo "  🎯 Select Mode"
    echo "=================================================="
    echo ""
    echo "  1) MetaGPT with OpenManus Integration (Recommended)"
    echo "  2) OpenManus Standalone (MCP Mode)"
    echo "  3) MetaGPT Standard (Software Company)"
    echo ""
    read -p "Enter choice [1-3] (default: 1): " choice
    choice=${choice:-1}
    
    case $choice in
        1) MODE="integrated" ;;
        2) MODE="standalone" ;;
        3) MODE="metagpt" ;;
        *)
            echo -e "${RED}Invalid choice${NC}"
            exit 1
            ;;
    esac
fi

echo ""
echo "=================================================="
echo "  🚀 Launching: $MODE mode"
if [ "$MODE" = "standalone" ] || [ "$MODE" = "mcp" ] || [ "$MODE" = "flow" ]; then
    echo "  OpenManus Type: $OPENMANUS_MODE"
fi
echo "=================================================="
echo ""

case $MODE in
    integrated)
        echo -e "${GREEN}Starting MetaGPT with OpenManus Integration${NC}"
        echo ""
        python metagpt_openmanus_integration.py
        ;;
    standalone|mcp)
        echo -e "${GREEN}Starting OpenManus Standalone (MCP Mode)${NC}"
        echo ""
        cd OpenManus
        case $OPENMANUS_MODE in
            single)
                echo -e "${YELLOW}Note: Using single mode. MCP mode is recommended for better integration.${NC}"
                python main.py
                ;;
            mcp)
                python run_mcp.py
                ;;
            *)
                echo -e "${RED}Invalid OpenManus mode: $OPENMANUS_MODE${NC}"
                echo "Valid options: single, mcp (default: mcp)"
                exit 1
                ;;
        esac
        ;;
    metagpt)
        echo -e "${GREEN}Starting MetaGPT Software Company${NC}"
        echo ""
        read -p "Enter your project idea: " idea
        python -c "from metagpt.software_company import generate_repo; generate_repo('$idea')"
        ;;
    *)
        echo -e "${RED}Invalid mode: $MODE${NC}"
        echo "Valid modes: integrated, standalone, mcp, metagpt"
        exit 1
        ;;
esac
