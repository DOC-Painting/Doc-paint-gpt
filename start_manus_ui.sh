#!/bin/bash
# Start Manus AI Complete System
# Starts all services, backend API, and frontend UI
#
# Usage:
#   ./start_manus_ui.sh [OPTIONS]
#
# Options:
#   --no-cleanup          Skip process cleanup
#   --help                Show this help message

# Don't exit on error during cleanup
# set -e will be enabled after cleanup is done

# Parse command line arguments
SKIP_CLEANUP=false

for arg in "$@"; do
    case $arg in
        --no-cleanup)
            SKIP_CLEANUP=true
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --no-cleanup          Skip process cleanup"
            echo "  --help                Show this help"
            echo ""
            echo "This script starts:"
            echo "  1. Neo4j (port 7475)"
            echo "  2. Redis (port 6379)"
            echo "  3. Docker (for sandbox)"
            echo "  4. Browser Container (VNC: 6080, DevTools: 9222)"
            echo "  5. Backend API (port 8000)"
            echo "  6. Frontend UI (port 5173)"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

echo "🚀 Starting Manus AI Complete System"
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

# Configuration
NEO4J_HOME="/home/thedoc/neo4j-community-5.26.5"
NEO4J_BIN="$NEO4J_HOME/bin/neo4j"

# Create logs directory if it doesn't exist
mkdir -p logs

# 0. Clean up existing processes
if [ "$SKIP_CLEANUP" = false ]; then
    echo -e "${BLUE}🧹 Cleaning up existing processes...${NC}"
    echo ""

    # 1. Kill all Python processes related to Manus/MetaGPT
    echo -e "${YELLOW}→ Killing Python processes...${NC}"
    pkill -9 -f "app.api_server" 2>/dev/null || true
    pkill -9 -f "api_server.py" 2>/dev/null || true
    pkill -9 -f "start_api.sh" 2>/dev/null || true
    
    # 2. Kill all Node/Vite processes
    echo -e "${YELLOW}→ Killing Node/Vite processes...${NC}"
    pkill -9 -f "vite" 2>/dev/null || true
    pkill -9 -f "npm run dev" 2>/dev/null || true
    pkill -9 -f "node.*vite" 2>/dev/null || true
    
    # 3. Stop browser Docker container
    echo -e "${YELLOW}→ Stopping browser container...${NC}"
    docker stop manus-browser 2>/dev/null || true
    docker rm manus-browser 2>/dev/null || true
    
    # 4. Kill processes on key ports (force)
    echo -e "${YELLOW}→ Killing processes on ports...${NC}"
    for port in 8000 5173 7474 7687 7475 6379 5900 6080 9222; do
        pid=$(lsof -ti:$port 2>/dev/null || true)
        if [ ! -z "$pid" ]; then
            echo -e "  Port $port (PID: $pid)"
            kill -9 $pid 2>/dev/null || true
        fi
    done
    
    # 4. Stop Neo4j gracefully first, then force if needed
    echo -e "${YELLOW}→ Stopping Neo4j...${NC}"
    if $NEO4J_BIN status 2>/dev/null | grep -q "is running"; then
        $NEO4J_BIN stop 2>/dev/null || true
        sleep 2
        # Force kill if still running
        pkill -9 -f "neo4j" 2>/dev/null || true
    fi
    
    # 5. Stop Redis gracefully first, then force if needed
    echo -e "${YELLOW}→ Stopping Redis...${NC}"
    if redis-cli ping 2>/dev/null | grep -q "PONG"; then
        redis-cli shutdown 2>/dev/null || true
        sleep 1
    fi
    pkill -9 -f "redis-server" 2>/dev/null || true
    
    # 6. Clean up Docker containers (terminal containers from previous runs)
    echo -e "${YELLOW}→ Cleaning up Docker containers...${NC}"
    if command -v docker &> /dev/null; then
        # Stop and remove ubuntu containers that might be orphaned terminals
        docker ps -q --filter "ancestor=ubuntu:latest" | xargs -r docker stop 2>/dev/null || true
        docker ps -aq --filter "ancestor=ubuntu:latest" | xargs -r docker rm 2>/dev/null || true
    fi
    
    # 7. Remove temp files
    echo -e "${YELLOW}→ Removing temp files...${NC}"
    rm -f /tmp/start_api.sh 2>/dev/null || true
    
    sleep 1
    echo -e "${GREEN}✅ Cleanup complete${NC}"
    echo ""
else
    echo -e "${YELLOW}⏭️  Skipping cleanup (--no-cleanup flag set)${NC}"
    echo ""
fi

# Enable strict error handling after cleanup
set -e

# 1. Start Neo4j
echo -e "${YELLOW}Starting Neo4j...${NC}"
if $NEO4J_BIN status 2>/dev/null | grep -q "is running"; then
    echo -e "${GREEN}✅ Neo4j already running${NC}"
else
    $NEO4J_BIN start
    sleep 3
    echo -e "${GREEN}✅ Neo4j started on port 7475${NC}"
fi
echo ""

# 2. Start Redis
echo -e "${YELLOW}Starting Redis...${NC}"
if redis-cli ping 2>/dev/null | grep -q "PONG"; then
    echo -e "${GREEN}✅ Redis already running${NC}"
else
    redis-server --daemonize yes
    sleep 1
    echo -e "${GREEN}✅ Redis started on port 6379${NC}"
fi
echo ""

# 3. Check Docker
echo -e "${YELLOW}Checking Docker...${NC}"
if docker ps > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Docker is running${NC}"
    # Clean check - show if there are existing containers
    CONTAINER_COUNT=$(docker ps -q | wc -l)
    if [ $CONTAINER_COUNT -gt 0 ]; then
        echo -e "  ℹ️  $CONTAINER_COUNT container(s) running"
    fi
else
    echo -e "${RED}❌ Docker daemon not running!${NC}"
    echo -e "${YELLOW}   Start with: sudo systemctl start docker${NC}"
    echo -e "${YELLOW}   Terminal sandbox will NOT work without Docker!${NC}"
fi
echo ""

# 4. Check Ollama
echo -e "${YELLOW}Checking Ollama...${NC}"
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Ollama is running on port 11434${NC}"
    
    # Check for required model
    if ollama list | grep -q "qwen3-vl:4b"; then
        echo -e "${GREEN}  ✅ qwen3-vl:4b available${NC}"
    else
        echo -e "${YELLOW}  ⚠️  qwen3-vl:4b not found (vision features will be limited)${NC}"
    fi
else
    echo -e "${RED}❌ Ollama not running!${NC}"
    echo -e "${YELLOW}   Start with: ollama serve${NC}"
    echo -e "${YELLOW}   System will work but vision features will be limited${NC}"
fi
echo ""

# 5. Start Browser Docker Container (if not running)
echo -e "${YELLOW}Starting Browser Container...${NC}"
BROWSER_CONTAINER_NAME="manus-browser"
BROWSER_IMAGE_NAME="manus-browser:latest"

# Check if browser image exists, build if not
if ! docker images | grep -q "$BROWSER_IMAGE_NAME"; then
    echo -e "${YELLOW}  Building browser image (first time only)...${NC}"
    cd OpenManus
    docker build -f Dockerfile.browser -t $BROWSER_IMAGE_NAME . || {
        echo -e "${RED}❌ Failed to build browser image${NC}"
        cd ..
    }
    cd ..
    echo -e "${GREEN}  ✅ Browser image built${NC}"
fi

# Stop existing browser container if running
if docker ps -a | grep -q "$BROWSER_CONTAINER_NAME"; then
    echo -e "${YELLOW}  Stopping existing browser container...${NC}"
    docker stop $BROWSER_CONTAINER_NAME 2>/dev/null || true
    docker rm $BROWSER_CONTAINER_NAME 2>/dev/null || true
fi

# Start browser container with VNC
echo -e "${YELLOW}  Starting browser with VNC...${NC}"
docker run -d \
    --name $BROWSER_CONTAINER_NAME \
    --init \
    --ipc=host \
    --cap-add=SYS_ADMIN \
    -p 5900:5900 \
    -p 6080:6080 \
    -p 9222:9222 \
    -v "$(pwd)/workspace:/workspace" \
    -e DISPLAY=:99 \
    -e VIEWPORT_WIDTH=1280 \
    -e VIEWPORT_HEIGHT=720 \
    $BROWSER_IMAGE_NAME

# Wait for VNC to be ready
echo -e "${YELLOW}  Waiting for VNC server...${NC}"
for i in {1..15}; do
    sleep 1
    if docker exec $BROWSER_CONTAINER_NAME pgrep -x websockify > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Browser container started${NC}"
        echo -e "${GREEN}  📺 VNC: ws://localhost:6080${NC}"
        echo -e "${GREEN}  🔧 DevTools: http://localhost:9222${NC}"
        break
    fi
    if [ $i -eq 15 ]; then
        echo -e "${YELLOW}  ⚠️  VNC may still be starting - check manually${NC}"
        echo -e "${YELLOW}     docker logs $BROWSER_CONTAINER_NAME${NC}"
    fi
done
echo ""

# 6. Start Backend API Server (in conda environment)
echo -e "${YELLOW}Starting Backend API Server...${NC}"
cd OpenManus
# Create a wrapper script to run in conda env
cat > /tmp/start_api.sh << 'EOF'
#!/bin/bash
eval "$(conda shell.bash hook)"
conda activate metagpt
exec python -m app.api_server
EOF
chmod +x /tmp/start_api.sh
nohup /tmp/start_api.sh > ../logs/api_server.log 2>&1 &
API_PID=$!
cd ..

# Wait for API server to start (with retries)
echo -e "${YELLOW}Waiting for API server to be ready...${NC}"
for i in {1..10}; do
    sleep 1
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Backend API started on port 8000 (PID: $API_PID)${NC}"
        break
    fi
    if [ $i -eq 10 ]; then
        echo -e "${RED}❌ Backend API failed to start after 10 seconds${NC}"
        echo -e "${YELLOW}   Check logs: tail -f logs/api_server.log${NC}"
        echo -e "${YELLOW}   Server may still be starting - check manually${NC}"
    fi
done
echo ""

# 6. Start Frontend UI
echo -e "${YELLOW}Starting Frontend UI...${NC}"
cd manus_ui_frontend

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}Installing frontend dependencies...${NC}"
    npm install
fi

nohup npm run dev > ../logs/frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..

# Wait for frontend to start
sleep 3

if curl -s http://localhost:5173 > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Frontend UI started on port 5173 (PID: $FRONTEND_PID)${NC}"
else
    echo -e "${RED}❌ Frontend failed to start${NC}"
    echo -e "${YELLOW}   Check logs: tail -f logs/frontend.log${NC}"
    exit 1
fi
echo ""

# 7. Service summary
echo "=================================================="
echo -e "${GREEN}  ✅ Manus AI System Ready!${NC}"
echo "=================================================="
echo ""
echo "  🌐 Frontend UI:    http://localhost:5173"
echo "  🔌 Backend API:    http://localhost:8000"
echo "  📊 Neo4j Browser:  http://localhost:7475"
echo "  🔍 Redis:          localhost:6379"
echo "  🤖 Ollama:         http://localhost:11434"
echo ""
echo "  📝 Logs:"
echo "     Backend:  tail -f logs/api_server.log"
echo "     Frontend: tail -f logs/frontend.log"
echo ""
echo "  🛑 To stop all services:"
echo "     pkill -f 'app.api_server'"
echo "     pkill -f 'vite'"
echo "     redis-cli shutdown"
echo "     $NEO4J_HOME/bin/neo4j stop"
echo ""
echo "=================================================="
echo -e "${BLUE}🎉 Open http://localhost:5173 in your browser!${NC}"
echo "=================================================="
echo ""

# Keep script running and show logs
echo "Press Ctrl+C to stop all services"
echo ""
tail -f logs/api_server.log logs/frontend.log
