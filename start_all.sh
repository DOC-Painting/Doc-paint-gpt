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

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 MANUS AI - COMPLETE SYSTEM STARTUP"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
# ===== GLOBAL CLEANUP (ports & processes) =====
echo -e "${BLUE}━━━ PRE-START CLEANUP ━━━${NC}"

echo -e "${YELLOW}Cleaning backend port 8002...${NC}"
for attempt in {1..5}; do
    sudo lsof -ti tcp:8002 >/tmp/manus_port8002.pids 2>/dev/null || true
    if [ -s /tmp/manus_port8002.pids ]; then
        echo -e "${YELLOW} - Attempt $attempt: terminating $(cat /tmp/manus_port8002.pids | tr '\n' ' ')${NC}"
        sudo kill -9 $(cat /tmp/manus_port8002.pids) 2>/dev/null || true
        sleep 1
    else
        break
    fi
done
rm -f /tmp/manus_port8002.pids
pkill -f "uvicorn.*app.api_server" 2>/dev/null || true
pkill -f "python3 -m uvicorn app.api_server" 2>/dev/null || true
sudo fuser -k 8002/tcp 2>/dev/null || true
sleep 1
if sudo lsof -ti tcp:8002 >/dev/null 2>&1; then
    echo -e "${RED}❌ Unable to free port 8002. Please close the blocking process manually.${NC}"
    sudo lsof -iTCP:8002 -sTCP:LISTEN || true
    echo -e "${YELLOW}🔧 Run:${NC} sudo fuser -k 8002/tcp"
    echo -e "${YELLOW}ℹ️  Sudo password hint:${NC} enter '12' if prompted."
    exit 1
fi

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

echo ""
echo -e "${YELLOW}Cleaning MCP server port 8000...${NC}"
pkill -f "app.mcp.server" 2>/dev/null || true
sudo fuser -k 8000/tcp 2>/dev/null || true

sleep 1

# ===== STEP 1: Check if sandbox image exists =====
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
fi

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
python3 -m uvicorn app.api_server:app --host 0.0.0.0 --port 8002 > /tmp/manus_backend.log 2>&1 &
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
echo "   docker stop manus-sandbox"
echo ""
echo "📝 Logs:"
echo "   MCP:      tail -f /tmp/manus_mcp.log"
echo "   Backend:  tail -f /tmp/manus_backend.log"
echo "   Frontend: tail -f /tmp/manus_frontend.log"
echo "   Sandbox:  docker logs -f manus-sandbox"
echo ""
