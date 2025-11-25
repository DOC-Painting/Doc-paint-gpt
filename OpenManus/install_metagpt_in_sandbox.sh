#!/bin/bash
# Install MetaGPT in Running Sandbox Container
# Converts host config to container-compatible config

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Installing MetaGPT in manus-sandbox Container"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if sandbox is running
if ! docker ps | grep -q manus-sandbox; then
    echo "❌ manus-sandbox is not running"
    echo "   Run: ./start_all.sh"
    exit 1
fi

echo "1️⃣ Creating Python virtual environment..."
docker exec manus-sandbox bash -c "python3 -m venv /opt/metagpt-venv" && echo "✅ Venv created"

echo ""
echo "2️⃣ Upgrading pip in venv..."
docker exec manus-sandbox bash -c "/opt/metagpt-venv/bin/pip install -q --upgrade pip setuptools wheel"

echo ""
echo "3️⃣ Installing MetaGPT core (without dependencies to bypass conflicts)..."
docker exec manus-sandbox bash -c "/opt/metagpt-venv/bin/pip install -q --no-deps metagpt" && echo "✅ MetaGPT core installed"

echo ""
echo "4️⃣ Installing core dependencies (newer versions)..."
docker exec manus-sandbox bash -c "/opt/metagpt-venv/bin/pip install -q \
    'openai>=1.109.1' \
    'pydantic>=2.10.6' \
    'aiohttp>=3.10.0' \
    'anthropic>=0.47.2' \
    'tiktoken>=0.7.0' \
    'tenacity>=8.2.3' \
    'PyYAML>=6.0.1' \
    'loguru>=0.6.0' \
    'typer>=0.9.0' \
    'fire>=0.4.0' \
    'beautifulsoup4>=4.12.3' \
    'pandas>=2.1.1' \
    'numpy>=1.26.4' \
    'playwright>=1.51.0' \
    'python-docx>=0.8.11' \
    'openpyxl>=3.1.5' \
    'lancedb>=0.4.0' \
    'faiss-cpu>=1.7.4'" && echo "✅ Core dependencies installed"

echo ""
echo "4️⃣b Installing ALL remaining MetaGPT dependencies (from requirements.txt)..."
docker exec manus-sandbox bash -c "/opt/metagpt-venv/bin/pip install -q \
    aiofiles==23.2.1 \
    anytree \
    chardet \
    channels==4.0.0 \
    'curl-cffi~=0.7.0' \
    'dashscope~=1.19.3' \
    gitignore-parser==0.1.9 \
    gitpython==3.1.40 \
    'google-generativeai==0.4.1' \
    'grpcio~=1.67.0' \
    'grpcio-tools~=1.62.3' \
    'grpcio-status~=1.62.3' \
    'httplib2~=0.22.0' \
    'httpx==0.28.1' \
    imap-tools==1.5.0 \
    ipykernel==6.27.1 \
    ipython==8.17.2 \
    ipywidgets==8.1.1 \
    jieba==0.42.1 \
    joblib \
    'libcst>=1.0.1' \
    meilisearch==0.21.0 \
    nbclient==0.9.0 \
    nbformat==5.9.2 \
    'networkx~=3.2.1' \
    Pillow \
    qdrant-client==1.7.0 \
    'qianfan~=0.4.4' \
    rank-bm25==0.2.2 \
    'redis~=5.0.0' \
    'rich~=13.6.0' \
    scikit-learn==1.3.2 \
    scipy \
    'socksio~=1.0.0' \
    ta==0.10.2 \
    threadpoolctl \
    tqdm==4.66.2 \
    typing-inspect==0.8.0 \
    'unidiff==0.7.5' \
    websocket-client==1.6.2 \
    'websockets>=10.0,<12.0' \
    wrapt==1.15.0 \
    'zhipuai~=2.1.5' \
    'gymnasium==0.29.1' \
    'boto3~=1.34.69'" && echo "✅ All MetaGPT dependencies installed"

echo ""
echo "5️⃣ Creating wrapper script..."
docker exec manus-sandbox bash -c 'cat > /usr/local/bin/metagpt << '\''EOF'\''
#!/bin/bash
/opt/metagpt-venv/bin/python -m metagpt.startup "$@"
EOF'
docker exec manus-sandbox chmod +x /usr/local/bin/metagpt && echo "✅ Wrapper created"

echo ""
echo "6️⃣ Setting up environment variables..."

# Get host IP for container to access host services
HOST_IP=$(docker exec manus-sandbox bash -c "getent hosts host.docker.internal | awk '{print \$1}'" 2>/dev/null || echo "172.17.0.1")

# Set environment variables in container (will be lost on restart, but good for testing)
docker exec manus-sandbox bash -c "cat >> /root/.bashrc << 'ENVEOF'
# MetaGPT Configuration (from host .env)
export DEEPSEEK_API_KEY=sk-a1911bb9d4304b23ae662068941168c1

# Neo4j
export NEO4J_URI=bolt://${HOST_IP}:7687
export NEO4J_USER=neo4j
export NEO4J_PASSWORD=BumBleBtuna1011*

# Postgres
export POSTGRES_URL=postgresql://postgres:BumBleBtuna1011*@${HOST_IP}:5432/manus_evidence

# Redis
export REDIS_HOST=${HOST_IP}
export REDIS_PORT=6379

# Ollama
export OLLAMA_BASE_URL=http://${HOST_IP}:11434
export OLLAMA_CODING_MODEL=qwen3-coder:latest
export OLLAMA_VISION_MODEL=qwen3-vl:4b
export OLLAMA_TERMINAL_MODEL=comanderanch/Linux-Buster:latest
export OLLAMA_EMBEDDING_MODEL=nomic-embed-text:v1.5
ENVEOF"

echo "✅ Environment variables set"

echo ""
echo "7️⃣ Generating container config from host config..."

# Create config2.yaml in container (MetaGPT looks in /root/.metagpt)
docker exec manus-sandbox bash -c "mkdir -p /root/.metagpt"

# Generate container-compatible config
cat > /tmp/metagpt_container_config.yaml << EOF
# MetaGPT Container Config (Auto-generated)
# Based on host config at /home/thedoc/metagpt/config/config2.yaml

browser:
  browser_type: chromium
  engine: playwright

code_llm:
  api_key: ollama
  api_type: ollama
  base_url: http://${HOST_IP}:11434/v1  # Points to host Ollama
  model: qwen3-coder:latest
  timeout: 60

vision_llm:
  api_key: ollama
  api_type: ollama
  base_url: http://${HOST_IP}:11434/v1  # Points to host Ollama
  model: qwen3-vl:4b
  timeout: 45

terminal_llm:
  api_key: ollama
  api_type: ollama
  base_url: http://${HOST_IP}:11434/v1  # Points to host Ollama
  model: comanderanch/Linux-Buster:latest
  timeout: 60

embedding:
  api_key: ollama
  api_type: ollama
  base_url: http://${HOST_IP}:11434/v1  # Points to host Ollama
  dimensions: 768
  embed_batch_size: 100
  model: nomic-embed-text:v1.5

llm:
  api_key: sk-a1911bb9d4304b23ae662068941168c1  # Your DeepSeek key (from OpenManus config)
  api_type: openai
  base_url: https://api.deepseek.com/v1
  model: deepseek-chat
  timeout: 120.0
  max_tokens: 4096
  temperature: 0.7

# Workspace configuration (inside container)
workspace:
  path: /workspace
  
repair_llm_output: true

# Database connections (pointing to host)
neo4j:
  uri: bolt://${HOST_IP}:7687
  username: neo4j
  password: BumBleBtuna1011*
  database: neo4j

redis:
  host: ${HOST_IP}
  port: 6379
  db: '0'
  password: ''

# Disable features that need host-specific setup for now
exp_pool:
  enabled: false

role_zero:
  enable_longterm_memory: false
EOF

# Copy config into container
docker cp /tmp/metagpt_container_config.yaml manus-sandbox:/root/.metagpt/config2.yaml
rm /tmp/metagpt_container_config.yaml
echo "✅ Config created at /root/.metagpt/config2.yaml"

echo ""
echo "8️⃣ Patching MetaGPT to disable research features (we use OpenManus for that)..."
# Comment out research-related imports in actions/__init__.py
docker exec manus-sandbox bash -c "sed -i 's/^from metagpt.actions.research import/#from metagpt.actions.research import/' /opt/metagpt-venv/lib/python3.12/site-packages/metagpt/actions/__init__.py"
docker exec manus-sandbox bash -c "sed -i 's/^from metagpt.actions.search_and_summarize import/#from metagpt.actions.search_and_summarize import/' /opt/metagpt-venv/lib/python3.12/site-packages/metagpt/actions/__init__.py"

# Comment out research actions in ActionType enum
docker exec manus-sandbox bash -c "sed -i 's/^    SEARCH_AND_SUMMARIZE = SearchAndSummarize/#    SEARCH_AND_SUMMARIZE = SearchAndSummarize/' /opt/metagpt-venv/lib/python3.12/site-packages/metagpt/actions/__init__.py"
docker exec manus-sandbox bash -c "sed -i 's/^    COLLECT_LINKS = CollectLinks/#    COLLECT_LINKS = CollectLinks/' /opt/metagpt-venv/lib/python3.12/site-packages/metagpt/actions/__init__.py"
docker exec manus-sandbox bash -c "sed -i 's/^    WEB_BROWSE_AND_SUMMARIZE = WebBrowseAndSummarize/#    WEB_BROWSE_AND_SUMMARIZE = WebBrowseAndSummarize/' /opt/metagpt-venv/lib/python3.12/site-packages/metagpt/actions/__init__.py"
docker exec manus-sandbox bash -c "sed -i 's/^    CONDUCT_RESEARCH = ConductResearch/#    CONDUCT_RESEARCH = ConductResearch/' /opt/metagpt-venv/lib/python3.12/site-packages/metagpt/actions/__init__.py"

# Comment out research-dependent roles
docker exec manus-sandbox bash -c "sed -i 's/^from metagpt.roles.searcher import/#from metagpt.roles.searcher import/' /opt/metagpt-venv/lib/python3.12/site-packages/metagpt/roles/__init__.py"
docker exec manus-sandbox bash -c "sed -i 's/^from metagpt.roles.sales import/#from metagpt.roles.sales import/' /opt/metagpt-venv/lib/python3.12/site-packages/metagpt/roles/__init__.py"
echo "✅ MetaGPT patched (research features disabled, coding features active)"

echo ""
echo "9️⃣ Testing MetaGPT installation..."
docker exec manus-sandbox /opt/metagpt-venv/bin/python -c "import metagpt; from metagpt.roles import ProductManager; print('✅ MetaGPT 0.8.1 imported successfully')"

echo ""
echo "🔟 Testing ProductManager role instantiation..."
docker exec manus-sandbox bash -c "cat > /tmp/test_metagpt.py << 'PYEOF'
from metagpt.roles import ProductManager
pm = ProductManager()
print('✅ ProductManager created successfully!')
print(f'✅ Role: {pm.profile}')
print(f'✅ Actions: {[a.__name__ for a in pm.actions]}')
PYEOF
/opt/metagpt-venv/bin/python /tmp/test_metagpt.py" 2>&1 | grep "✅"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ MetaGPT Installation Complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📋 Summary:"
echo "   - MetaGPT installed in: /opt/metagpt-venv"
echo "   - Config location: /root/.metagpt/config2.yaml"
echo "   - CLI command: metagpt"
echo "   - Python import: /opt/metagpt-venv/bin/python -m metagpt"
echo ""
echo "🔧 Configuration:"
echo "   - LLM: DeepSeek (via OpenAI API)"
echo "   - Code LLM: Ollama qwen3-coder:latest"
echo "   - Vision LLM: Ollama qwen3-vl:4b"
echo "   - Terminal LLM: Ollama Linux-Buster:latest"
echo "   - Embeddings: Ollama nomic-embed-text:v1.5"
echo "   - All Ollama models: http://${HOST_IP}:11434"
echo "   - Neo4j: bolt://${HOST_IP}:7687"
echo "   - Postgres: ${HOST_IP}:5432/manus_evidence"
echo "   - Redis: ${HOST_IP}:6379"
echo ""
echo "🧪 Test it:"
echo '   docker exec manus-sandbox bash -c "cd /workspace && metagpt \"create a hello world script\""'
echo ""
echo "⚠️  Note: This install is temporary. It will be lost if you recreate the container."
echo "   To persist, add it to Dockerfile.unified-sandbox later."
echo ""
echo "💡 What we did:"
echo "   - Installed MetaGPT with newer dependencies (forced compatibility)"
echo "   - Disabled research features (OpenManus handles that)"
echo "   - Kept all coding features (ProductManager, Architect, Engineer roles)"
echo "   - Connected to your LLMs (DeepSeek, Ollama qwen3-coder, etc.)"
echo ""
