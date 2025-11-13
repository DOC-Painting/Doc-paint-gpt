#!/bin/bash
# Fast build for Unified Manus Sandbox (uses base images)

set -e

cd "$(dirname "$0")"

echo "⚡ Building Unified Manus Sandbox (FAST)..."
echo ""

# Check if base images exist
if ! docker image inspect manus-base-python-deps:latest >/dev/null 2>&1; then
    echo "❌ Base images not found!"
    echo ""
    echo "Please build base images first:"
    echo "  ./docker/build-base-images.sh"
    echo ""
    exit 1
fi

# Fast build using base images
docker build \
    -f Dockerfile.fast \
    -t manus-unified-sandbox:latest \
    .

echo ""
echo "✅ Fast build complete!"
echo ""
echo "🚀 To run the container:"
echo "   docker-compose -f docker-compose.unified.yml up -d"
echo ""
echo "⚡ Rebuild time: ~10-30 seconds!"
