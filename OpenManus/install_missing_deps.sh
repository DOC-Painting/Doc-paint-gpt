#!/bin/bash
# Install remaining MetaGPT dependencies

echo "📦 Installing remaining MetaGPT dependencies..."

docker exec manus-sandbox bash -c "/opt/metagpt-venv/bin/pip install -q \
    aiofiles==23.2.1 \
    aioredis~=2.0.1 \
    anytree \
    channels==4.0.0 \
    gitignore-parser==0.1.9 \
    gitpython==3.1.40 \
    libcst==1.0.1 \
    meilisearch==0.21.0 \
    networkx~=3.2.1 \
    Pillow \
    qdrant-client==1.7.0 \
    rank-bm25==0.2.2 \
    scikit-learn==1.3.2 \
    semantic-kernel==0.4.3.dev0 \
    socksio~=1.0.0 \
    ta==0.10.2 \
    typing-inspect==0.8.0 \
    websocket-client==1.6.2 \
    websockets~=11.0 \
    wrapt==1.15.0 \
    rich~=13.6.0"

echo "✅ Dependencies installed"

echo ""
echo "🧪 Testing MetaGPT..."
docker exec manus-sandbox /opt/metagpt-venv/bin/python -c "import metagpt; from metagpt.roles import ProductManager; print('✅ MetaGPT imports working!')"

echo ""
echo "🎯 Testing CLI..."
docker exec manus-sandbox metagpt --help | head -15
