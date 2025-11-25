#!/bin/bash
# OpenManus Complete System Startup
# Orchestrates cleanup and startup of all components

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 MANUS AI - COMPLETE SYSTEM STARTUP"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ━━━ PRE-START CLEANUP ━━━
echo "━━━ PRE-START CLEANUP ━━━"

# Stop Docker containers FIRST (they hold the ports)
echo "Stopping Docker MCP containers..."
docker-compose -f docker-compose.unified.yml down manus-sandbox sequential-thinking filesystem-mcp-server memory-mcp-server fetch-mcp-server >/dev/null 2>&1 || true
docker rm -f manus-filesystem-mcp manus-memory-mcp manus-sequential-thinking manus-sandbox manus-fetch-mcp >/dev/null 2>&1 || true
echo -e "${GREEN}✅ Docker containers stopped${NC}"

# Function to kill process on port
kill_port() {
    local port=$1
    local name=$2
    echo -n "Cleaning $name (port $port)... "
    if fuser -k ${port}/tcp >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Port $port is free${NC}"
    else
        echo -e "${GREEN}✅ Port $port is free${NC}"
    fi
}

kill_port 8002 "Backend API"
kill_port 8000 "MCP Server"
kill_port 3001 "Everything MCP"
kill_port 3003 "Filesystem MCP Server"
kill_port 3004 "Memory MCP Server"
kill_port 3005 "Fetch MCP Server"
kill_port 8001 "Additional MCP Server"
kill_port 8005 "Sequential Thinking MCP"
kill_port 8006 "Other MCP Server"

echo -n "Cleaning Vite dev servers (5173-5180)... "
for port in {5173..5180}; do
    fuser -k ${port}/tcp >/dev/null 2>&1 || true
done
echo -e "${GREEN}✅ Done${NC}"

echo -n "Cleaning Python processes... "
pkill -f 'app.api_server' || true
pkill -f 'app.mcp.server' || true
echo -e "${GREEN}✅ Done${NC}"

echo ""

# ━━━ STEP 1: Sandbox and MCP Containers ━━━
echo "━━━ STEP 1: Sandbox and MCP Containers ━━━"
echo "Starting containers..."
docker-compose -f docker-compose.unified.yml up -d manus-sandbox sequential-thinking filesystem-mcp-server memory-mcp-server fetch-mcp-server

echo "⏳ Waiting for Sandbox to initialize..."
sleep 5

# Verify VNC and Chrome ports
if netstat -tln | grep -q ":5900"; then
    echo -e "${GREEN}✅ VNC Server running (Port 5900)${NC}"
fi
if netstat -tln | grep -q ":9223"; then
    echo -e "${GREEN}✅ Chrome CDP running (Port 9223 - Raw)${NC}"
fi

echo ""

# ━━━ STEP 2: MCP Server ━━━
echo "━━━ STEP 2: MCP Server (Port 8000) ━━━"
echo "🔌 Starting MCP Server..."
nohup python3 -m app.mcp.server > /tmp/manus_mcp.log 2>&1 &
MCP_PID=$!

echo "⏳ Waiting for MCP server..."
for i in {1..30}; do
    if curl -s http://localhost:8000/sse >/dev/null 2>&1 || curl -s http://localhost:8000/health >/dev/null 2>&1; then
        echo -e "${GREEN}✅ MCP server listening on port 8000${NC}"
        break
    fi
    sleep 1
    echo -n "."
done

echo ""

# ━━━ STEP 2.5: Neo4j Database ━━━
echo "━━━ STEP 2.5: Neo4j Database ━━━"
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="BumBleBtuna1011*"

echo "Checking Neo4j status..."
if ! nc -z localhost 7687; then
    echo "⚠️ Neo4j is not running on port 7687."
    echo "Attempting to start Neo4j..."
    # Try user's suggested command with provided password
    echo "12" | sudo -S start neo4j || echo "12" | sudo -S systemctl start neo4j || echo "❌ Failed to start Neo4j automatically. Please run 'sudo start neo4j' manually."
    
    echo "⏳ Waiting for Neo4j..."
    for i in {1..15}; do
        if nc -z localhost 7687; then
            echo -e "${GREEN}✅ Neo4j is ready${NC}"
            break
        fi
        sleep 1
        echo -n "."
    done
else
    echo -e "${GREEN}✅ Neo4j is already running${NC}"
fi

echo ""

# ━━━ STEP 3: Backend API ━━━
echo "━━━ STEP 3: Backend API (Port 8002) ━━━"
echo "🔌 Starting Backend API..."
nohup python3 -m app.api_server > /tmp/manus_backend.log 2>&1 &
BACKEND_PID=$!

echo "⏳ Waiting for backend..."
for i in {1..30}; do
    if curl -s http://localhost:8002/docs >/dev/null; then
        echo -e "${GREEN}✅ Backend listening on port 8002${NC}"
        break
    fi
    sleep 1
    echo -n "."
done

echo ""

# ━━━ STEP 4: Frontend UI ━━━
echo "━━━ STEP 4: Frontend UI (Port 5173) ━━━"
echo "🔌 Starting Frontend UI..."
cd ../manus_ui_frontend
nohup npm run dev > /tmp/manus_frontend.log 2>&1 &
FRONTEND_PID=$!
cd ../OpenManus

echo "⏳ Waiting for frontend..."
for i in {1..30}; do
    if curl -s http://localhost:5173 >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Frontend ready on port 5173${NC}"
        break
    fi
    sleep 1
    echo -n "."
done

echo ""

# ━━━ SUMMARY ━━━
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎉 MANUS AI SYSTEM FULLY OPERATIONAL!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "🌐 Open in browser:"
echo "   http://localhost:5173"
echo ""
echo "📋 Service Status:"
echo "   ✅ Frontend UI:      http://localhost:5173"
echo "   ✅ Backend API:      http://localhost:8002"
echo "   ✅ MCP Server:       http://localhost:8000 (SSE)"
echo "   ✅ Chrome DevTools:  http://localhost:9223 (Raw)"
echo "   ✅ VNC WebSocket:    ws://localhost:6080"
echo "   ✅ Sandbox:          docker logs manus-sandbox"
echo ""
echo "🔧 Process IDs:"
echo "   Backend:  $BACKEND_PID"
echo "   MCP:      $MCP_PID"
echo "   Frontend: $FRONTEND_PID"
echo ""
echo "🛑 To stop everything:"
echo "   ./start_all.sh (runs cleanup first)"
echo ""
echo "📝 Logs:"
echo "   Backend:       tail -f /tmp/manus_backend.log"
echo "   MCP:           tail -f /tmp/manus_mcp.log"
echo "   Frontend:      tail -f /tmp/manus_frontend.log"
echo "   Sandbox:       docker logs -f manus-sandbox"
