#!/bin/bash
# Qdrant Installation and Setup for OpenManus Tool Catalogue

echo "🚀 Installing Qdrant Vector Database..."

# Option 1: Python Client Installation (Recommended)
echo "📦 Installing Qdrant Python client..."
pip install qdrant-client

# Option 2: Docker Installation (For standalone server)
echo "🐳 Installing Qdrant via Docker..."
docker run -p 6333:6333 -p 6334:6334 \
    -v $(pwd)/qdrant_storage:/qdrant/storage \
    qdrant/qdrant:latest

# Option 3: System Installation (Alternative)
echo "⚙️  Alternative: System installation..."
curl -L https://github.com/qdrant/qdrant/releases/latest/download/qdrant-x86_64-unknown-linux-gnu.tar.gz \
    -o qdrant.tar.gz
tar -xzf qdrant.tar.gz
chmod +x qdrant
./qdrant --config ./config/qdrant.yaml

echo "✅ Qdrant installation complete!"
echo "🔗 Default endpoints:"
echo "   - REST API: http://localhost:6333"
echo "   - gRPC API: http://localhost:6334"
echo ""
echo "Next steps:"
echo "1. pip install qdrant-client"
echo "2. Create collection with 768 dimensions"
echo "3. Upload tool catalogue embeddings"