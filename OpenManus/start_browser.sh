#!/bin/bash
# Browser Container Internal Startup Script
# Starts Xvfb (virtual display), VNC server, and WebSocket proxy
# This runs INSIDE the Docker container

set -e

echo "🚀 Starting Browser Automation Container..."

# Use environment variables or defaults
DISPLAY=${DISPLAY:-:99}
VIEWPORT_WIDTH=${VIEWPORT_WIDTH:-1280}
VIEWPORT_HEIGHT=${VIEWPORT_HEIGHT:-720}
VNC_PORT=${VNC_PORT:-5900}
WEBSOCKET_VNC_PORT=${WEBSOCKET_VNC_PORT:-6080}

echo "📺 Display: $DISPLAY"
echo "🖼️  Viewport: ${VIEWPORT_WIDTH}x${VIEWPORT_HEIGHT}"
echo "🔌 VNC Port: $VNC_PORT"
echo "🌐 WebSocket VNC Port: $WEBSOCKET_VNC_PORT"

# Start Xvfb (X Virtual Frame Buffer) - creates virtual display
echo "🖥️  Starting Xvfb..."
Xvfb $DISPLAY -screen 0 ${VIEWPORT_WIDTH}x${VIEWPORT_HEIGHT}x24 \
    -ac \
    -nolisten tcp \
    -nolisten unix \
    +extension GLX \
    +render \
    -noreset &
XVFB_PID=$!
echo "✅ Xvfb started (PID: $XVFB_PID)"

# Wait for X server to be ready
sleep 2

# Start x11vnc (VNC server for remote viewing)
echo "🔌 Starting x11vnc..."
x11vnc -display $DISPLAY \
    -forever \
    -shared \
    -rfbport $VNC_PORT \
    -nopw \
    -quiet \
    -bg \
    -xkb \
    -threads

echo "✅ VNC server started on port $VNC_PORT"

# Wait for VNC to be ready
sleep 1

# Start websockify to proxy WebSocket connections to VNC
echo "🌐 Starting websockify..."
websockify ${WEBSOCKET_VNC_PORT} localhost:${VNC_PORT} &
WEBSOCKIFY_PID=$!
echo "✅ Websockify started on port ${WEBSOCKET_VNC_PORT} (PID: $WEBSOCKIFY_PID)"

# Wait for websockify to be ready
sleep 1

# Verify services are running
echo ""
echo "🔍 Verifying services..."
if pgrep -x Xvfb > /dev/null; then
    echo "  ✅ Xvfb is running"
else
    echo "  ❌ Xvfb failed to start!"
fi

if pgrep -x x11vnc > /dev/null; then
    echo "  ✅ x11vnc is running"
else
    echo "  ❌ x11vnc failed to start!"
fi

if pgrep -x websockify > /dev/null; then
    echo "  ✅ websockify is running"
else
    echo "  ❌ websockify failed to start!"
fi

echo ""
echo "✨ Browser container infrastructure ready!"
echo ""

# Start Chromium with DevTools enabled for remote control
echo "🌐 Starting Chromium with DevTools..."
export DISPLAY=$DISPLAY

# Find Chromium binary in Playwright installation
CHROMIUM_BIN=$(find /ms-playwright -name chrome -type f 2>/dev/null | head -1)

if [ -z "$CHROMIUM_BIN" ]; then
    echo "❌ Chromium binary not found!"
    exit 1
fi

echo "✅ Found Chromium: $CHROMIUM_BIN"

# Launch Chromium with:
# - Remote debugging for browser-use to connect
# - No sandbox (required in Docker)
# - Window positioned at top-left (0,0) to maximize viewable area
# TODO: Add Rango extension loading later: --load-extension=/workspace/extensions/rango
$CHROMIUM_BIN \
    --remote-debugging-port=9222 \
    --remote-debugging-address=0.0.0.0 \
    --no-sandbox \
    --disable-dev-shm-usage \
    --disable-blink-features=AutomationControlled \
    --window-size=${VIEWPORT_WIDTH},${VIEWPORT_HEIGHT} \
    --window-position=0,0 \
    --user-data-dir=/workspace/chrome-data \
    --no-first-run \
    --no-default-browser-check \
    about:blank &

CHROMIUM_PID=$!
echo "✅ Chromium started (PID: $CHROMIUM_PID)"

# Wait for DevTools to be ready
echo "🔧 Waiting for Chrome DevTools..."
for i in {1..10}; do
    sleep 1
    if curl -s http://localhost:9222/json/version > /dev/null 2>&1; then
        echo "✅ Chrome DevTools ready on port 9222"
        break
    fi
    if [ $i -eq 10 ]; then
        echo "⚠️  DevTools may still be starting..."
    fi
done

echo ""
echo "🎉 Browser container fully operational!"
echo "📺 VNC: vnc://localhost:$VNC_PORT"
echo "🌐 WebSocket VNC: ws://localhost:$WEBSOCKET_VNC_PORT"
echo "🔧 Chrome DevTools: http://localhost:9222"
echo "📁 Workspace: /workspace"
echo ""
echo "Ready for browser-use connections from backend!"
echo ""

# Keep container running and monitor Chromium
wait $CHROMIUM_PID
