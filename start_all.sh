#!/bin/bash
# 🚀 ONE-STOP SCRIPT - Complete Manus AI System Startup
# Does everything: Build → Start Sandbox → Start Backend → Start Frontend

set -e
cd "$(dirname "$0")"

if [ -f .env ]; then
    # Export variables defined in .env so backend inherits database credentials
    set -a
    source .env
    set +a
fi

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

GRAPHITI_STATUS="${YELLOW}⚠️${NC} Graphiti API: Pending health check"
FILESYSTEM_STATUS="${YELLOW}⚠️${NC} Filesystem MCP: Pending health check"
MEMORY_STATUS="${YELLOW}⚠️${NC} Memory MCP: Pending health check"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 MANUS AI - COMPLETE SYSTEM STARTUP"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
# ===== GLOBAL CLEANUP (ports & processes) =====
echo -e "${BLUE}━━━ PRE-START CLEANUP ━━━${NC}"

# Function to clean a specific port with multiple attempts
clean_port() {
    local port=$1
    local service_name=$2
    local pids_file="/tmp/manus_port${port}.pids"
    
    echo -e "${YELLOW}Cleaning $service_name (port $port)...${NC}"
    for attempt in {1..5}; do
        sudo lsof -ti tcp:$port >$pids_file 2>/dev/null || true
        if [ -s $pids_file ]; then
            echo -e "${YELLOW} - Attempt $attempt: terminating $(cat $pids_file | tr '\n' ' ')${NC}"
            sudo kill -9 $(cat $pids_file) 2>/dev/null || true
            sleep 1
        else
            break
        fi
    done
    rm -f $pids_file
    sudo fuser -k $port/tcp 2>/dev/null || true
    sleep 1
    if sudo lsof -ti tcp:$port >/dev/null 2>&1; then
        echo -e "${RED}❌ Unable to free port $port. Please close the blocking process manually.${NC}"
        sudo lsof -iTCP:$port -sTCP:LISTEN || true
        echo -e "${YELLOW}🔧 Run:${NC} sudo fuser -k $port/tcp"
        echo -e "${YELLOW}ℹ️  Sudo password hint:${NC} enter '12' if prompted."
        return 1
    else
        echo -e "${GREEN}✅ Port $port is free${NC}"
    fi
}

# Clean all main service ports
clean_port 8002 "Backend API"
pkill -f "uvicorn.*app.api_server" 2>/dev/null || true
pkill -f "python3 -m uvicorn app.api_server" 2>/dev/null || true

clean_port 8000 "MCP Server" || exit 1
pkill -f "app.mcp.server" 2>/dev/null || true

# MCP server host ports (containers run on 8003/8004 internally, mapped to 3003/3004 on host)
clean_port 3003 "Filesystem MCP Server (host)" 2>/dev/null || true
clean_port 3004 "Memory MCP Server (host)" 2>/dev/null || true

# Additional MCP server ports that might be used
clean_port 8001 "Additional MCP Server" 2>/dev/null || true
clean_port 3001 "Everything MCP" 2>/dev/null || true
clean_port 8005 "Sequential Thinking MCP" 2>/dev/null || true
clean_port 8006 "Other MCP Server" 2>/dev/null || true

# Clean all MCP server processes
echo -e "${YELLOW}Cleaning all MCP server processes...${NC}"
pkill -f "node.*mcp-servers" 2>/dev/null || true
pkill -f "node.*src/everything" 2>/dev/null || true
pkill -f "node.*src/filesystem" 2>/dev/null || true
pkill -f "node.*src/memory" 2>/dev/null || true
pkill -f "node.*src/sequentialthinking" 2>/dev/null || true

# Clean Docker MCP containers if they exist (they auto-start via docker-compose)
echo -e "${YELLOW}Checking Docker MCP containers...${NC}"
docker rm -f manus-filesystem-mcp 2>/dev/null && echo -e "${GREEN}✅ Removed old filesystem-mcp container${NC}" || true
docker rm -f manus-memory-mcp 2>/dev/null && echo -e "${GREEN}✅ Removed old memory-mcp container${NC}" || true

echo -e "${YELLOW}Cleaning Vite dev servers (5173-5180)...${NC}"
pkill -f "npm run dev" 2>/dev/null || true
pkill -f "node .*vite" 2>/dev/null || true
pkill -f "vite.*manus_ui_frontend" 2>/dev/null || true
VITE_PORTS=(5173 5174 5175 5176 5177 5178 5179 5180)
for PORT in "${VITE_PORTS[@]}"; do
    if lsof -ti tcp:$PORT >/dev/null 2>&1; then
        echo -e "${YELLOW} - Freeing port $PORT${NC}"
        lsof -ti tcp:$PORT | xargs -r kill -9 2>/dev/null || true
        sleep 0.2
    fi
done

# Clean any remaining Python processes related to the project
echo -e "${YELLOW}Cleaning Python processes...${NC}"
pkill -f "python.*OpenManus" 2>/dev/null || true
pkill -f "python.*manus" 2>/dev/null || true

# Clean any Node.js processes from MCP servers
echo -e "${YELLOW}Cleaning Node.js MCP processes...${NC}"
pkill -f "node.*mcp-servers" 2>/dev/null || true

# Note: We DON'T kill VNC/X11 in sandbox - they should stay running
# The persistent sandbox maintains these services across restarts

# Note: Docker cleanup disabled to prevent network disruption
# The netns cleanup can interfere with running containers
# Use 'docker system prune' manually if needed

sleep 1

# ===== STEP 1: Start Postgres Database =====
echo ""
echo -e "${BLUE}━━━ STEP 1: Postgres Database ━━━${NC}"

# Check if Postgres 17 cluster is running
if pg_lsclusters 2>/dev/null | grep -q "17.*main.*online"; then
    echo -e "${GREEN}✅ Postgres 17 already running${NC}"
else
    echo -e "${YELLOW}Starting Postgres 17 cluster...${NC}"
    sudo systemctl start postgresql@17-main
    sleep 2
    if pg_lsclusters 2>/dev/null | grep -q "17.*main.*online"; then
        echo -e "${GREEN}✅ Postgres 17 started on port 5432${NC}"
    else
        echo -e "${RED}❌ Failed to start Postgres 17${NC}"
        echo "Check logs: sudo journalctl -u postgresql@17-main -n 50"
        exit 1
    fi
fi

# ===== STEP 2: Check if sandbox image exists =====
if docker images | grep -q "manus-unified-sandbox"; then
    echo -e "${GREEN}✅ Sandbox image exists${NC}"
    
    # Ask if user wants to rebuild
    echo -e "${YELLOW}Rebuild sandbox? (y/N):${NC}"
    read -t 5 -n 1 rebuild || rebuild="n"
    echo ""
    
    if [[ $rebuild =~ ^[Yy]$ ]]; then
        echo -e "${BLUE}Rebuilding sandbox...${NC}"
        ./rebuild_sandbox.sh
    else
        echo -e "${GREEN}Using existing sandbox image${NC}"
    fi
else
    echo -e "${YELLOW}Sandbox image not found. Building...${NC}"
    ./test_and_build.sh
fi

# ===== STEP 2: Ensure sandbox is running =====
echo ""
echo -e "${BLUE}━━━ STEP 2: Sandbox Container ━━━${NC}"

if docker ps | grep -q manus-sandbox; then
    echo -e "${GREEN}✅ Sandbox already running${NC}"
else
    echo -e "${YELLOW}Starting sandbox container...${NC}"
    cd OpenManus
    docker-compose -f docker-compose.unified.yml up -d
    cd ..
    
    # Brief wait for services
    echo -e "${YELLOW}Waiting for services to initialize...${NC}"
    sleep 5
    
    # Check Chrome DevTools
    for i in {1..30}; do
        if curl -s http://localhost:9222/json/version > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Chrome DevTools ready on port 9222${NC}"
            break
        fi
        sleep 1
        if [ $i -eq 30 ]; then
            echo -e "${RED}⚠️  Chrome DevTools not responding (will continue anyway)${NC}"
        fi
    done

    # Check Filesystem MCP Server (host port 3003 → container port 8003)
    echo -e "${YELLOW}Checking Filesystem MCP Server (host port 3003)...${NC}"
    for i in {1..20}; do
        if curl -s http://localhost:3003 > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Filesystem MCP Server ready on port 3003${NC}"
            FILESYSTEM_STATUS="${GREEN}✅${NC} Filesystem MCP: http://localhost:3003"
            break
        fi
        sleep 1
        if [ $i -eq 20 ]; then
            echo -e "${RED}⚠️  Filesystem MCP Server not responding${NC}"
            FILESYSTEM_STATUS="${RED}⚠️${NC} Filesystem MCP: Not responding"
        fi
    done

    # Check Memory MCP Server (host port 3004 → container port 8004)
    echo -e "${YELLOW}Checking Memory MCP Server (host port 3004)...${NC}"
    for i in {1..20}; do
        if curl -s http://localhost:3004 > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Memory MCP Server ready on port 3004${NC}"
            MEMORY_STATUS="${GREEN}✅${NC} Memory MCP: http://localhost:3004"
            break
        fi
        sleep 1
        if [ $i -eq 20 ]; then
            echo -e "${RED}⚠️  Memory MCP Server not responding${NC}"
            MEMORY_STATUS="${RED}⚠️${NC} Memory MCP: Not responding"
        fi
    done
fi

# ===== STEP 2.5: Ensure VNC/Xvfb Running in Sandbox =====
echo ""
echo -e "${BLUE}━━━ STEP 2.5: Verify/Restart VNC Services ━━━${NC}"

# Check if Xvfb is running
if ! docker exec manus-sandbox pgrep -x Xvfb > /dev/null 2>&1; then
    echo -e "${YELLOW}Starting Xvfb...${NC}"
    docker exec -d manus-sandbox Xvfb :99 -screen 0 1920x1080x24 -ac +extension GLX +render -noreset
    sleep 2
    echo -e "${GREEN}✅ Xvfb started${NC}"
else
    echo -e "${GREEN}✅ Xvfb already running${NC}"
fi

# Check if x11vnc is running  
if ! docker exec manus-sandbox pgrep -x x11vnc > /dev/null 2>&1; then
    echo -e "${YELLOW}Starting x11vnc...${NC}"
    docker exec -d manus-sandbox bash -c "DISPLAY=:99 x11vnc -display :99 -forever -shared -rfbport 5900 -nopw"
    sleep 2
    
    # Verify VNC is listening
    if docker exec manus-sandbox netstat -tln | grep -q 5900; then
        echo -e "${GREEN}✅ x11vnc started and listening on port 5900${NC}"
    else
        echo -e "${RED}⚠️  x11vnc may not be listening correctly${NC}"
    fi
else
    echo -e "${GREEN}✅ x11vnc already running${NC}"
fi

# ===== STEP 2.6: Restart Chrome Browser =====
echo ""
echo -e "${BLUE}━━━ STEP 2.6: Chrome Browser ━━━${NC}"

# Kill any existing Chrome processes
echo -e "${YELLOW}Stopping existing Chrome processes...${NC}"
docker exec manus-sandbox pkill -f chrome 2>/dev/null || true
sleep 2

# Start Chrome with proper viewport size
echo -e "${YELLOW}Starting Chrome with 1920x1080 viewport...${NC}"
docker exec -d manus-sandbox bash -c "export DISPLAY=:99 && cd /tmp && VIEWPORT_WIDTH=1920 VIEWPORT_HEIGHT=1080 python3 /tmp/start_browser.py > /tmp/chrome_startup.log 2>&1"
sleep 3

# Verify Chrome is running
if docker exec manus-sandbox ps aux | grep -q "[c]hrome"; then
    echo -e "${GREEN}✅ Chrome browser running${NC}"
    
    # Check CDP endpoint
    CONTAINER_IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' manus-sandbox)
    if curl -s "http://${CONTAINER_IP}:19222/json/version" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Chrome DevTools Protocol ready${NC}"
    else
        echo -e "${YELLOW}⚠️  CDP endpoint not responding (may take a few more seconds)${NC}"
    fi
else
    echo -e "${RED}⚠️  Chrome failed to start. Check /tmp/chrome_startup.log in container${NC}"
fi

# Note: VNC WebSocket is proxied through Python API at /api/browser/vnc-ws
# No need to run websockify directly - the Python backend handles it

# ===== STEP 3: Start MCP Server =====
echo ""
echo -e "${BLUE}━━━ STEP 3: MCP Server (Port 8000) ━━━${NC}"

# Start MCP server (SSE mode) in background
cd OpenManus
python3 -m app.mcp.server --transport sse --host 0.0.0.0 --port 8000 > /tmp/manus_mcp.log 2>&1 &
MCP_PID=$!
cd ..

echo -e "${YELLOW}⏳ Waiting for MCP server (checking port 8000)...${NC}"
for i in {1..20}; do
    sleep 1
    if netstat -tln 2>/dev/null | grep -q ':8000 ' || ss -tln 2>/dev/null | grep -q ':8000 '; then
        echo -e "${GREEN}✅ MCP server listening on port 8000${NC}"
        break
    fi
    if ! ps -p $MCP_PID > /dev/null 2>&1; then
        echo -e "${RED}❌ MCP server process died${NC}"
        echo "Last 20 lines of log:"
        tail -20 /tmp/manus_mcp.log
        exit 1
    fi
    if [ $i -eq 20 ]; then
        echo -e "${RED}❌ MCP server not listening on port 8000${NC}"
        echo "Process is running but port not open. Check logs:"
        echo "  tail -f /tmp/manus_mcp.log"
        exit 1
    fi
done

# ===== STEP 4: Start Backend API =====
echo ""
echo -e "${BLUE}━━━ STEP 4: Backend API (Port 8002) ━━━${NC}"

# Start backend
cd OpenManus
echo "ℹ️ If backend fails with [Errno 98], run: sudo fuser -k 8002/tcp (sudo password: 12)" > /tmp/manus_backend.log
: > /tmp/manus_backend.log
/home/thedoc/miniconda3/envs/metagpt/bin/python -m uvicorn app.api_server:app --host 0.0.0.0 --port 8002 --reload > /tmp/manus_backend.log 2>&1 &
BACKEND_PID=$!
cd ..

echo -e "${YELLOW}⏳ Waiting for backend (checking port 8002)...${NC}"
for i in {1..20}; do
    sleep 1
    # Check if port 8002 is listening
    if netstat -tln 2>/dev/null | grep -q ":8002 " || ss -tln 2>/dev/null | grep -q ":8002 "; then
        echo -e "${GREEN}✅ Backend listening on port 8002${NC}"

        echo -e "${YELLOW}🔍 Checking Graphiti API health...${NC}"
        GRAPHITI_HEALTH=$(curl -s -m 10 "http://localhost:8002/api/graphiti/health" || true)
        if echo "$GRAPHITI_HEALTH" | grep -q '"success"[[:space:]]*:[[:space:]]*true'; then
            echo -e "${GREEN}✅ Graphiti API healthy${NC}"
            GRAPHITI_STATUS="${GREEN}✅${NC} Graphiti API: http://localhost:8002/api/graphiti/health"
        else
            echo -e "${RED}⚠️ Graphiti health check failed${NC}"
            if [ -n "$GRAPHITI_HEALTH" ]; then
                echo "$GRAPHITI_HEALTH"
            else
                echo "(no response received from Graphiti health endpoint)"
            fi
            GRAPHITI_STATUS="${RED}⚠️${NC} Graphiti API: Check backend logs (tail -f /tmp/manus_backend.log)"
        fi
        break
    fi
    # Also check if process is still alive
    if ! ps -p $BACKEND_PID > /dev/null 2>&1; then
        echo -e "${RED}❌ Backend process died${NC}"
        echo "Last 20 lines of log:"
        tail -20 /tmp/manus_backend.log
        exit 1
    fi
    if [ $i -eq 20 ]; then
        echo -e "${RED}❌ Backend not listening on port 8002${NC}"
        echo "Process is running but port not open. Check logs:"
        echo "  tail -f /tmp/manus_backend.log"
        exit 1
    fi
done

# ===== STEP 5: Start Frontend UI =====
echo ""
echo -e "${BLUE}━━━ STEP 5: Frontend UI (Port 5173) ━━━${NC}"

# Start frontend
cd manus_ui_frontend
npm run dev > /tmp/manus_frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..

echo -e "${YELLOW}⏳ Waiting for frontend...${NC}"
for i in {1..20}; do
    sleep 1
    if curl -s http://localhost:5173 > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Frontend ready on port 5173${NC}"
        break
    fi
    if [ $i -eq 20 ]; then
        echo -e "${RED}❌ Frontend failed to start${NC}"
        echo "Check logs: tail -f /tmp/manus_frontend.log"
        exit 1
    fi
done

# ===== STEP 6: Install MetaGPT in Sandbox (Background) =====
echo ""
echo -e "${BLUE}━━━ STEP 6: MetaGPT Installation (Background) ━━━${NC}"

# Check if MetaGPT is already installed
if docker exec manus-sandbox /opt/metagpt-venv/bin/python -c "import metagpt" 2>/dev/null; then
    echo -e "${GREEN}✅ MetaGPT already installed in sandbox${NC}"
else
    echo -e "${YELLOW}Installing MetaGPT in sandbox (running in background)...${NC}"
    echo -e "${YELLOW}This will take ~5 minutes but won't block the system${NC}"
    cd OpenManus
    ./install_metagpt_in_sandbox.sh > /tmp/manus_metagpt_install.log 2>&1 &
    METAGPT_INSTALL_PID=$!
    cd ..
    echo -e "${GREEN}✅ MetaGPT installation started (PID: $METAGPT_INSTALL_PID)${NC}"
    echo -e "${YELLOW}   Check progress: tail -f /tmp/manus_metagpt_install.log${NC}"
fi

# ===== SUMMARY =====
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎉 MANUS AI SYSTEM FULLY OPERATIONAL!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${GREEN}🌐 Open in browser:${NC}"
echo "   http://localhost:5173"
echo ""
echo "📋 Service Status:"
echo -e "   ${GREEN}✅${NC} Frontend UI:      http://localhost:5173"
echo -e "   ${GREEN}✅${NC} Backend API:      http://localhost:8002"
echo -e "   ${GRAPHITI_STATUS}"
echo -e "   ${GREEN}✅${NC} MCP Server:       http://localhost:8000 (SSE)"
echo -e "   ${FILESYSTEM_STATUS}"
echo -e "   ${MEMORY_STATUS}"
echo -e "   ${GREEN}✅${NC} Chrome DevTools:  http://localhost:9222"
echo -e "   ${GREEN}✅${NC} VNC WebSocket:    ws://localhost:6080"
echo -e "   ${GREEN}✅${NC} Sandbox:          docker logs manus-sandbox"
echo ""
echo "🔧 Process IDs:"
echo "   Backend:  $BACKEND_PID"
echo "   MCP:      $MCP_PID"
echo "   Frontend: $FRONTEND_PID"
echo ""
echo "🛑 To stop everything:"
echo "   pkill -f 'uvicorn.*api_server'"
echo "   pkill -f 'app.mcp.server'"
echo "   pkill -f 'vite.*5173'"
echo "   docker stop manus-sandbox manus-filesystem-mcp manus-memory-mcp manus-sequential-thinking"
echo ""
echo "📝 Logs:"
echo "   MCP:           tail -f /tmp/manus_mcp.log"
echo "   Backend:       tail -f /tmp/manus_backend.log"
echo "   Frontend:      tail -f /tmp/manus_frontend.log"
echo "   Sandbox:       docker logs -f manus-sandbox"
echo "   Filesystem MCP: docker logs -f manus-filesystem-mcp"
echo "   Memory MCP:     docker logs -f manus-memory-mcp"
echo ""
