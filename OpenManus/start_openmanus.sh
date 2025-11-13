#!/bin/bash
# OpenManus One-Stop Start Script
# Starts all required services and launches OpenManus

set -e  # Exit on error

echo "🚀 Starting OpenManus with all services..."
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if a service is running
check_service() {
    local service_name=$1
    local check_command=$2
    
    if eval "$check_command" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ $service_name is running${NC}"
        return 0
    else
        echo -e "${YELLOW}⚠️  $service_name is not running${NC}"
        return 1
    fi
}

# Function to start a service
start_service() {
    local service_name=$1
    local start_command=$2
    local check_command=$3
    
    echo -e "${YELLOW}Starting $service_name...${NC}"
    
    if check_service "$service_name" "$check_command"; then
        echo -e "${GREEN}$service_name already running, skipping${NC}"
        return 0
    fi
    
    eval "$start_command"
    sleep 2
    
    if check_service "$service_name" "$check_command"; then
        echo -e "${GREEN}✅ $service_name started successfully${NC}"
    else
        echo -e "${RED}❌ Failed to start $service_name${NC}"
        return 1
    fi
}

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Checking and Starting Services"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 1. Check/Start Neo4j
start_service \
    "Neo4j" \
    "/home/thedoc/neo4j-community-5.26.5/bin/neo4j start" \
    "/home/thedoc/neo4j-community-5.26.5/bin/neo4j status | grep -q 'is running'"

echo ""

# 2. Check/Start Redis
start_service \
    "Redis" \
    "redis-server --daemonize yes" \
    "redis-cli ping | grep -q PONG"

echo ""

# 3. Check Ollama
if check_service "Ollama" "curl -s http://localhost:11434/api/tags > /dev/null"; then
    echo -e "${GREEN}✅ Ollama is running${NC}"
else
    echo -e "${YELLOW}⚠️  Ollama is not running. Start it with: ollama serve${NC}"
    echo -e "${YELLOW}   OpenManus will still work with DeepSeek, but vision model won't be available${NC}"
fi

echo ""

# 4. Verify models
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Verifying Models"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check Ollama models
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    if ollama list | grep -q "nomic-embed-text:v1.5"; then
        echo -e "${GREEN}✅ nomic-embed-text:v1.5 (embeddings 768d)${NC}"
    else
        echo -e "${YELLOW}⚠️  nomic-embed-text:v1.5 not found${NC}"
    fi
    
    if ollama list | grep -q "qwen3-vl:4b"; then
        echo -e "${GREEN}✅ qwen3-vl:4b (vision)${NC}"
    else
        echo -e "${YELLOW}⚠️  qwen3-vl:4b not found${NC}"
    fi
    
    if ollama list | grep -q "qwen3-coder:latest"; then
        echo -e "${GREEN}✅ qwen3-coder:latest (coding)${NC}"
    else
        echo -e "${YELLOW}⚠️  qwen3-coder:latest not found${NC}"
    fi
    
    if ollama list | grep -q "gemma3:27b"; then
        echo -e "${GREEN}✅ gemma3:27b (main)${NC}"
    else
        echo -e "${YELLOW}⚠️  gemma3:27b not found${NC}"
    fi
    
    if ollama list | grep -q "gemma3:27b-it-qat"; then
        echo -e "${GREEN}✅ gemma3:27b-it-qat (instruction thinking)${NC}"
    else
        echo -e "${YELLOW}⚠️  gemma3:27b-it-qat not found${NC}"
    fi
    
    if ollama list | grep -q "comanderanch/Linux-Buster:latest"; then
        echo -e "${GREEN}✅ comanderanch/Linux-Buster:latest (terminal)${NC}"
    else
        echo -e "${YELLOW}⚠️  comanderanch/Linux-Buster:latest not found${NC}"
    fi
fi

echo ""

# 5. Check conda environment
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Environment Check"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [[ "$CONDA_DEFAULT_ENV" == "metagpt" ]]; then
    echo -e "${GREEN}✅ Running in metagpt conda environment${NC}"
else
    echo -e "${YELLOW}⚠️  Not in metagpt environment. Activating...${NC}"
    eval "$(conda shell.bash hook)"
    conda activate metagpt
fi

echo ""

# 6. Verify configuration
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Configuration Check"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ -f "config/config.toml" ]; then
    echo -e "${GREEN}✅ config.toml exists${NC}"
    
    # Check if API key is configured
    if grep -q "sk-a1911bb9d4304b23ae662068941168c1" config/config.toml; then
        echo -e "${GREEN}✅ DeepSeek API key configured${NC}"
    else
        echo -e "${YELLOW}⚠️  DeepSeek API key not found in config${NC}"
    fi
else
    echo -e "${RED}❌ config.toml not found!${NC}"
    echo "   Run: cp config/config.example.toml config/config.toml"
    exit 1
fi

echo ""

# 7. Service Summary
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Service Status Summary"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Neo4j:    http://localhost:7475"
echo "Redis:    localhost:6379"
echo "Ollama:   http://localhost:11434"
echo ""

# 8. Launch OpenManus
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Launching OpenManus"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${GREEN}Starting OpenManus...${NC}"
echo ""
echo "Choose your mode:"
echo "  1) Single Agent (main.py) - Default"
echo "  2) MCP Tools (run_mcp.py)"
echo "  3) Multi-Agent Flow (run_flow.py) - Experimental"
echo ""
read -p "Enter choice [1-3] (default: 1): " choice
choice=${choice:-1}

case $choice in
    1)
        echo -e "${GREEN}🚀 Launching Single Agent mode...${NC}"
        python main.py
        ;;
    2)
        echo -e "${GREEN}🚀 Launching MCP Tools mode...${NC}"
        python run_mcp.py
        ;;
    3)
        echo -e "${GREEN}🚀 Launching Multi-Agent Flow mode...${NC}"
        python run_flow.py
        ;;
    *)
        echo -e "${RED}Invalid choice. Defaulting to Single Agent mode...${NC}"
        python main.py
        ;;
esac
