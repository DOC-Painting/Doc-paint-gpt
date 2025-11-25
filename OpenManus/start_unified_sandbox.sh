#!/bin/bash
# Unified Manus Sandbox Startup Script
# --- OPTIMIZED FOR STARTUP SPEED ---
# Starts: Xvfb + VNC + Chromium (in parallel)
# Provides: Terminal + File System + Browser

set -e

# Allow optional instance argument (default 0 for backward compatibility)
INSTANCE_ID=${1:-0}
export INSTANCE_ID

echo "🚀 Starting Unified Manus Sandbox (Speed Optimized)..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Environment configuration
export DISPLAY=${DISPLAY:-:99}
export VIEWPORT_WIDTH=${VIEWPORT_WIDTH:-1280}
export VIEWPORT_HEIGHT=${VIEWPORT_HEIGHT:-720}
DISPLAY_NUM=$(echo $DISPLAY | sed 's/://')
XVFB_SOCKET="/tmp/.X11-unix/X${DISPLAY_NUM}"

echo "📺 Display: $DISPLAY"
echo "🖼️  Viewport: ${VIEWPORT_WIDTH}x${VIEWPORT_HEIGHT}"
echo "📁 Workspace: /workspace"

# ===== Helper Functions for Smart Waiting =====

# Polls for a file to exist
wait_for_file() {
    local file=$1
    local name=$2
    INSTANCE_ID=${INSTANCE_ID:-0}
    export INSTANCE_ID
    echo "⏳ Waiting for $name..."
    for i in {1..50}; do # 5-second timeout (50 * 0.1s)
        if [ -e "$file" ]; then
            echo "✅ $name is ready."
            return 0
        fi
        sleep 0.1
    done
    echo "❌ Timeout waiting for $name ($file)"
    return 1
}

# Polls for a port to be listening
wait_for_port() {
    local port=$1
    local name=$2
    local grep_pattern=":$port"
    echo "⏳ Waiting for $name on port $port..."
    for i in {1..50}; do # 5-second timeout
        if netstat -tln | grep -q "$grep_pattern"; then
            echo "✅ $name is ready on port $port."
            return 0
        fi
        echo "Attempt $i: Port $port not ready yet"
        sleep 0.1
    done
    echo "❌ Timeout waiting for $name (Port $port)"
    echo "Current listening ports:"
    netstat -tln | head -10
    return 1
}

# ===== Python Script for Playwright =====
# Define this first for script readability

# Create Python script to launch browser with Playwright
cat > /tmp/start_browser.py << 'PYEOF'
import asyncio
import signal
import sys
from playwright.async_api import async_playwright
import os

# Global flag to keep running
keep_running = True

def signal_handler(signum, frame):
    global keep_running
    print(f"\n🛑 Received signal {signum}, shutting down gracefully...")
    keep_running = False

# Register signal handlers
signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

async def start_browser():
    global keep_running
    
    async with async_playwright() as p:
        # Use launch_persistent_context for user data directory
        context = await p.chromium.launch_persistent_context(
            user_data_dir='/workspace/.chrome-data',
            headless=False,
            args=[
                '--remote-debugging-port=9222',
                '--remote-debugging-address=0.0.0.0', # Bind to all interfaces
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-blink-features=AutomationControlled',
                '--enable-gpu-rasterization',
                '--enable-zero-copy',
                '--enable-features=VulkanFromANGLE,DefaultANGLEVulkan',
                '--use-gl=egl',
                '--enable-accelerated-video-decode',
                '--enable-accelerated-mjpeg-decode',
                '--ignore-gpu-blocklist',
                f'--window-size={os.getenv("VIEWPORT_WIDTH", "1280")},{os.getenv("VIEWPORT_HEIGHT", "720")}',
                '--window-position=0,0',  # Position browser at top-left
                '--no-first-run',
                '--no-default-browser-check'
            ]
        )
        
        page = await context.new_page()
        await page.goto('about:blank')
        
        print("✅ Chromium started via Playwright", flush=True)
        print(f"🔧 Chrome DevTools (local): http://127.0.0.1:9222", flush=True)
        print("🔒 Browser will stay open until container stops", flush=True)
        
        try:
            while keep_running:
                await asyncio.sleep(1)
        except (KeyboardInterrupt, asyncio.CancelledError):
            print("\n🛑 Interrupt received")
        finally:
            print("🔄 Closing browser...", flush=True)
            await context.close()

if __name__ == "__main__":
    try:
        asyncio.run(start_browser())
    except Exception as e:
        print(f"❌ Browser script error: {e}", file=sys.stderr, flush=True)
        sys.exit(1)
PYEOF

# ===== Step 1: Start Virtual Display (Xvfb) =====
echo ""
echo "🖥️  Starting Xvfb..."

# Clean up any stale lock files
rm -f /tmp/.X${DISPLAY_NUM}-lock $XVFB_SOCKET 2>/dev/null || true

Xvfb $DISPLAY -screen 0 ${VIEWPORT_WIDTH}x${VIEWPORT_HEIGHT}x24 \
    -ac \
    +extension GLX \
    +render \
    -noreset &
XVFB_PID=$!

# Use smart wait instead of sleep 2
wait_for_file $XVFB_SOCKET "Xvfb socket"

if ! ps -p $XVFB_PID > /dev/null; then
    echo "❌ Xvfb failed to start"
    exit 1
fi
echo "✅ Xvfb started (PID: $XVFB_PID)"


# ===== Step 2: Start VNC (x11vnc) =====

echo ""
echo "🚀 Launching VNC server..."

echo "🔌 Starting x11vnc (optimized for AI vision quality)..."
echo "   🎨 Full color depth for vision models"
echo "   📊 High quality (75%), no scaling"
x11vnc -display $DISPLAY \
    -forever \
    -shared \
    -rfbport 5900 \
    -nopw \
    -quiet \
    -bg \
    -xkb \
    -threads \
    -o /var/log/x11vnc.log 2>&1

# Show initial log output for visibility
echo "--- x11vnc log (initial 40 lines) ---"
tail -n 40 /var/log/x11vnc.log 2>/dev/null || true

# Allow x11vnc a moment to start and capture its PID
sleep 1
X11VNC_PID=$(pgrep -n x11vnc || true)
if [ -z "$X11VNC_PID" ] || ! ps -p "$X11VNC_PID" >/dev/null 2>&1; then
    echo "❌ x11vnc failed to start (check authentication/log output)"
    echo "--- x11vnc log ---"
    tail -n 40 /var/log/x11vnc.log 2>/dev/null || true
    exit 1
fi

# Wait for VNC server to be reachable before moving on
wait_for_port 5900 "x11vnc"
if ! pgrep -x x11vnc > /dev/null; then
    echo "❌ x11vnc started but died while waiting for port"
    echo "--- x11vnc log ---"
    tail -n 40 /var/log/x11vnc.log 2>/dev/null || true
    exit 1
fi
echo "✅ VNC process is running"

# ===== Step 3: Start Chromium =====
echo "🌐 Starting Chromium via Playwright..."
echo "🧹 Cleaning Chrome profile locks..."
rm -rf /workspace/.chrome-data/Singleton* /workspace/.chrome-data/.org.chromium.Chromium.* 2>/dev/null || true
echo "🧹 Ensuring Chrome DevTools port 9222 is free..."
fuser -k 9222/tcp 2>/dev/null || true

python3 /tmp/start_browser.py > /tmp/chromium.log 2>&1 &
CHROMIUM_PID=$!


# ===== Step 4: Wait for Chrome to become ready =====
wait_for_port 9222 "Chrome DevTools (local)"
if ! ps -p $CHROMIUM_PID > /dev/null 2>&1; then
    echo "❌ Chromium failed to start!"
    echo "Playwright/Chromium log:"
    cat /tmp/chromium.log
    exit 1
fi
echo "✅ Chromium process is running (PID: $CHROMIUM_PID)"


# ===== Step 5: Start Proxies and Final Checks =====

# Use socat to proxy Chrome DevTools from localhost to all interfaces
echo ""
echo "🔌 Setting up DevTools proxy..."
socat TCP-LISTEN:19222,bind=0.0.0.0,fork,reuseaddr TCP:127.0.0.1:9222 2>/dev/null &
wait_for_port 19222 "DevTools Proxy"

# Wait for DevTools API to be ready (faster poll)
echo "🔧 Verifying Chrome DevTools API..."
for i in {1..50}; do # 5-second timeout
    if curl -s http://127.0.0.1:9222/json/version > /dev/null 2>&1; then
        echo "✅ Chrome DevTools API is responsive."
        break
    fi
    if [ $i -eq 50 ]; then
        echo "⚠️  DevTools API check timed out. Proceeding anyway."
    fi
    sleep 0.1
done

# ===== Summary =====
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎉 Unified Manus Sandbox Ready!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📺 VNC: vnc://localhost:5900 (Proxied by FastAPI)"
echo "🔧 Chrome DevTools (Proxied): http://localhost:19222"
echo "   (Local): http://127.0.0.1:9222"
echo "📁 Workspace: /workspace"
echo ""
echo "Ready for browser-use agent control!"
echo ""

# Keep container running - monitor ALL critical processes
echo "🔄 Monitoring critical processes..."
while true; do
    # Check if Xvfb is still running
    if ! ps -p $XVFB_PID > /dev/null 2>&1; then
        echo "⚠️  Xvfb died! Restarting..."
        Xvfb $DISPLAY -screen 0 ${VIEWPORT_WIDTH}x${VIEWPORT_HEIGHT}x24 -ac +extension GLX +render -noreset &
        XVFB_PID=$!
        sleep 2
    fi
    
    # Check if x11vnc is still running
    if ! pgrep -x x11vnc > /dev/null 2>&1; then
        echo "⚠️  x11vnc died! Restarting..."
        x11vnc -display $DISPLAY -forever -shared -rfbport 5900 -nopw -quiet -bg -xkb -threads -o /var/log/x11vnc.log 2>&1
        sleep 2
    fi
    
    # Check if Chromium is still running
    if ! ps -p $CHROMIUM_PID > /dev/null 2>&1; then
        echo "⚠️  Chromium died! Restarting..."
        python3 /tmp/start_browser.py > /tmp/chromium.log 2>&1 &
        CHROMIUM_PID=$!
        sleep 5
    fi
    
    # Wait before next check
    sleep 10
done
