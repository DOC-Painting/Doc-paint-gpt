#!/bin/bash
# Quick rebuild of sandbox with fixes
# Uses Docker cache - only rebuilds changed layers

set -e
cd "$(dirname "$0")"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔄 Quick Rebuild Sandbox with Fixes"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Stop existing container
echo "🛑 Stopping existing container..."
docker stop manus-sandbox 2>/dev/null || true
docker rm manus-sandbox 2>/dev/null || true

# Rebuild (uses cache for unchanged layers)
echo ""
echo "🏗️  Rebuilding with fixes..."
cd OpenManus
docker build -t manus-unified-sandbox:latest -f Dockerfile.unified-sandbox .

# Start immediately
echo ""
echo "🚀 Starting sandbox..."
docker-compose -f docker-compose.unified.yml up -d
cd ..

echo ""
echo "✅ Sandbox started! Chrome launching in background..."
echo ""
echo "To check status:"
echo "  docker logs manus-sandbox"
echo "  curl http://localhost:9222/json/version"
echo ""
