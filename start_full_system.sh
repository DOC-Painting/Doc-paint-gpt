#!/bin/bash
# Start Full Manus AI System
# Assumes sandbox is already running from test_and_build.sh

set -e
cd "$(dirname "$0")"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Starting Full Manus AI System"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if sandbox is running
if ! docker ps | grep -q manus-sandbox; then
    echo -e "${YELLOW}⚠️  Sandbox not running. Starting it now...${NC}"
    cd OpenManus
    docker-compose -f docker-compose.unified.yml up -d
    cd ..
    
    # Wait for Chrome DevTools
    echo -e "${YELLOW}⏳ Waiting for Chrome DevTools...${NC}"
    i=0
    while true; do
        i=$((i + 1))
        sleep 2
        if curl -s http://localhost:9222/json/version > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Sandbox ready!${NC}"
            break
        fi
        if [ $((i % 10)) -eq 0 ]; then
            echo "  Still waiting... (${i} checks)"
        fi
    done
else
    echo -e "${GREEN}✅ Sandbox already running${NC}"
fi

echo ""
echo -e "${BLUE}Starting Backend API on port 8002...${NC}"

# Kill any existing backend
pkill -f "uvicorn.*api_server" 2>/dev/null || true
sleep 1

# Start backend
cd OpenManus
python3 -m uvicorn app.api_server:app --host 0.0.0.0 --port 8002 --reload &
BACKEND_PID=$!
cd ..

# Wait for backend
echo -e "${YELLOW}⏳ Waiting for backend...${NC}"
for i in {1..30}; do
    sleep 1
    if curl -s http://localhost:8002/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Backend ready on port 8002${NC}"
        break
    fi
done

echo ""
echo -e "${BLUE}Starting Frontend UI on port 5173...${NC}"

# Kill any existing frontend
pkill -f "vite.*5173" 2>/dev/null || true
sleep 1

# Start frontend
cd manus_ui_frontend
npm run dev &
FRONTEND_PID=$!
cd ..

# Wait for frontend
echo -e "${YELLOW}⏳ Waiting for frontend...${NC}"
for i in {1..30}; do
    sleep 1
    if curl -s http://localhost:5173 > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Frontend ready on port 5173${NC}"
        break
    fi
done

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎉 MANUS AI SYSTEM RUNNING!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "🌐 Frontend UI:      http://localhost:5173"
echo "🔧 Backend API:      http://localhost:8002"
echo "🔧 Chrome DevTools:  http://localhost:9222"
echo "📺 VNC WebSocket:    ws://localhost:6080"
echo "🐋 Sandbox:          docker logs manus-sandbox"
echo ""
echo "Process IDs:"
echo "  Backend:  $BACKEND_PID"
echo "  Frontend: $FRONTEND_PID"
echo ""
echo "To stop:"
echo "  pkill -f 'uvicorn.*api_server'"
echo "  pkill -f 'vite.*5173'"
echo "  docker stop manus-sandbox"
echo ""
