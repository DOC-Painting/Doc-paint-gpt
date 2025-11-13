#!/bin/bash
# Simple VNC startup script

set -e

echo "Starting simple VNC server..."

# Clean up any existing X server
rm -f /tmp/.X* 2>/dev/null || true

# Start Xvfb
export DISPLAY=:99
Xvfb $DISPLAY -screen 0 1280x720x24 -ac +extension GLX +render -noreset &
XVFB_PID=$!

echo "Xvfb started (PID: $XVFB_PID)"

# Wait for X server to be ready
sleep 2

# Start x11vnc
echo "Starting x11vnc..."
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

echo "VNC server started on port 5900"

# Keep container running
echo "Container is ready. VNC available on port 5900"
tail -f /dev/null