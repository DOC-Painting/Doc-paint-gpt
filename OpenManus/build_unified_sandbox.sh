#!/bin/bash
# Build Unified Manus Sandbox Container

set -e

echo "🏗️  Building Unified Manus Sandbox..."
echo ""

cd "$(dirname "$0")"

# Build the unified container (force rebuild with --no-cache)
docker build \
    --no-cache \
    -f Dockerfile.unified-sandbox \
    -t manus-unified-sandbox:latest \
    .

echo ""
echo "✅ Build complete!"
echo ""
echo "🚀 To run the container:"
echo "   docker run -d --name manus-sandbox \\"
echo "     -p 5900:5900 \\"
echo "     -p 6080:6080 \\"
echo "     -p 9222:9222 \\"
echo "     -v manus-workspace:/workspace \\"
echo "     manus-unified-sandbox:latest"
echo ""
echo "🔗 Or use docker-compose:"
echo "   docker-compose -f docker-compose.unified.yml up -d"
