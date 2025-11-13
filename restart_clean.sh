#!/bin/bash
# Clean restart script - removes old images and ensures fresh start

set -e

echo "🧹 Cleaning up old Docker images..."

# Remove old manus-unified-sandbox image
docker rmi manus-unified-sandbox:latest 2>/dev/null || echo "  (No old image to remove)"

# Stop and remove any existing containers
docker stop manus-sandbox 2>/dev/null || true
docker rm manus-sandbox 2>/dev/null || true

# Kill any processes on critical ports
echo "🧹 Killing processes on ports..."
for port in 8002 5173 6080 9222 5900; do
    pid=$(lsof -ti:$port 2>/dev/null || true)
    if [ ! -z "$pid" ]; then
        echo "  Killing port $port (PID: $pid)"
        kill -9 $pid 2>/dev/null || true
        sudo fuser -k ${port}/tcp 2>/dev/null || true
    fi
done

# Wait a moment for ports to clear
echo "⏳ Waiting for ports to fully release..."
sleep 5

echo "✅ Cleanup complete!"
echo ""
echo "Now rebuild and start:"
echo "  cd /home/thedoc/metagpt/OpenManus"
echo "  ./build_unified_sandbox.sh"
echo "  cd .."
echo "  ./start_manus_ui.sh"
