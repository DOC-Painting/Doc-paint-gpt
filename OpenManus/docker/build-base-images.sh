#!/bin/bash
# Build all base images for fast Manus Sandbox builds

set -e

# Change to OpenManus directory (parent of docker/)
cd "$(dirname "$0")/.."

echo "🏗️  Building Manus Sandbox Base Images..."
echo "This will take ~2 minutes but only needs to be done once"
echo ""

# Build system base
echo "📦 Step 1/3: Building system base..."
docker build \
    -f docker/base-images/system/Dockerfile \
    -t manus-base-system:latest \
    .

echo "✅ System base complete"
echo ""

# Build chromium layer
echo "🌐 Step 2/3: Building chromium layer..."
docker build \
    -f docker/base-images/chromium/Dockerfile \
    -t manus-base-chromium:latest \
    .

echo "✅ Chromium layer complete"
echo ""

# Build python deps layer
echo "🐍 Step 3/3: Building python dependencies layer..."
docker build \
    -f docker/base-images/python-deps/Dockerfile \
    -t manus-base-python-deps:latest \
    .

echo "✅ Python dependencies complete"
echo ""
echo "🎉 All base images built successfully!"
echo ""
echo "Now you can use fast builds with:"
echo "  docker build -f Dockerfile.fast -t manus-unified-sandbox:latest ."
echo ""
echo "Fast rebuilds will only take ~10-30 seconds!"
