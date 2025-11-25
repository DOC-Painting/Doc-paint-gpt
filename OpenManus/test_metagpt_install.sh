#!/bin/bash
# Test MetaGPT installation in existing sandbox container
# This checks for dependency conflicts WITHOUT rebuilding

set -e

echo "🔍 Testing MetaGPT installation in manus-sandbox..."
echo ""

# Check if sandbox is running
if ! docker ps | grep -q manus-sandbox; then
    echo "❌ manus-sandbox is not running"
    echo "   Run: ./start_all.sh"
    exit 1
fi

echo "1️⃣ Checking current environment..."
docker exec manus-sandbox bash -c "pip list | grep -E 'browser-use|playwright|pydantic|openai|aiohttp'"

echo ""
echo "2️⃣ Testing MetaGPT installation (dry-run)..."
docker exec manus-sandbox bash -c "pip install --dry-run metagpt 2>&1 | grep -E 'Would install|Requirement already satisfied|ERROR' || true"

echo ""
echo "3️⃣ If you see conflicts above, we'll need to adjust the approach."
echo "   If it looks clean, we can proceed with actual installation."
echo ""
read -p "Proceed with actual MetaGPT installation? (y/N) " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "📥 Installing MetaGPT..."
    docker exec manus-sandbox bash -c "pip install metagpt"
    
    echo ""
    echo "✅ MetaGPT installed! Verifying..."
    docker exec manus-sandbox bash -c "python3 -c 'import metagpt; print(f\"MetaGPT {metagpt.__version__} installed successfully\")'"
    docker exec manus-sandbox bash -c "which metagpt"
    
    echo ""
    echo "🎉 Done! MetaGPT is ready in manus-sandbox"
else
    echo ""
    echo "⏭️  Skipped installation"
fi
