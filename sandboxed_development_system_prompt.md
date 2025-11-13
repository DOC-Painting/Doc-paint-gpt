# Sandboxed Development - Quick Reference

**Essential commands for your complete tech stack: Go Fiber v3, Python, React, Neo4j, Docker, ADK, A2A SDK, WebSocket, JSON RPC, Framer Motion, and more. Architecture-first development approach.**

---

## 🏗️ Hierarchical Development Philosophy

**Always start with architecture, then implement specifics**

```bash
# 1. System Design First
# - Define component boundaries
# - Plan data flow patterns  
# - Identify integration points
# - Consider scalability patterns

# 2. Component Hierarchy Planning
# - Backend services (Go Fiber v3 + FastAPI)
# - Frontend layer (React + Tailwind + Framer Motion)
# - Data layer (Neo4j graph patterns + Cypher)
# - Communication layer (MCP + A2A + WebSocket + JSON RPC)
# - Agent layer (Google Agent Development Kit + A2A SDK)
# - Infrastructure layer (Docker + Linux/Debian)

# 3. Integration Testing Strategy
# - Service-to-service contracts
# - Graph database query patterns
# - Real-time communication flows
# - Cross-platform compatibility
# - Agent-to-agent communication patterns
```

---

## ⚡ Quick Commands by Tech Stack

### Go Fiber v3 Backend

```bash
# Project Setup
go mod init your-project
go get -u github.com/gofiber/fiber/v3@latest
go get -u github.com/gofiber/fiber/v3/middleware/cors
go get -u github.com/gofiber/fiber/v3/middleware/logger

# Development
go run main.go                    # Run Go Fiber app
go run -tags=dev main.go         # Development mode
fiber dev                        # Fiber development server
fiber build                      # Build for production

# Testing & Debugging
go test -v ./...                 # Run all tests
go test -race ./...             # Race condition testing
go mod tidy                     # Clean dependencies
go fmt ./...                    # Format code
```

### Python FastAPI Services + Environment Management

```bash
# Python Environment Setup (uv - modern package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh
uv init my-project
uv add fastapi uvicorn sqlalchemy psycopg2-binary
uv sync                           # Install dependencies

# Alternative: conda/miniconda environments
conda create -n myenv python=3.11
conda activate myenv
conda install -c conda-forge fastapi uvicorn sqlalchemy

# Traditional venv
python -m venv venv && source venv/bin/activate
pip install fastapi uvicorn[standard] sqlalchemy psycopg2-binary

# Development
fastapi dev app.py              # FastAPI dev server
uvicorn app:app --reload       # Uvicorn with auto-reload
uvicorn app:app --host 0.0.0.0 --port 8000  # Production

# Testing
pytest                         # Run tests
pytest -v                     # Verbose output
pytest --cov=app             # With coverage
uv pip freeze > requirements.txt # Generate requirements
```

### React + Tailwind CSS + Framer Motion Frontend

```bash
# Project Setup
npx create-react-app myapp
cd myapp
npm install @tailwindcss/postcss autoprefixer

# Framer Motion Setup
npm install framer-motion
npm install axios react-router-dom

# Tailwind Setup
npx tailwindcss init -p        # Initialize Tailwind
# Configure tailwind.config.js with your content paths

# Development
npm start                     # React development server
npm run build                # Production build
npm run test                 # Run tests
npm run eject               # Eject (use carefully)

# Tailwind Commands
npm run build:css           # Build Tailwind CSS
npx tailwindcss -i ./src/styles/input.css -o ./dist/output.css --watch

# Framer Motion Examples
# Import: import { motion } from 'framer-motion'
# Usage: <motion.div animate={{ opacity: 1 }} transition={{ duration: 0.5 }}>
```

### Docker + Docker Compose

```bash
# Docker Setup
docker --version              # Check Docker installation
docker-compose --version      # Check Docker Compose

# Container Management
docker build -t myapp .       # Build image from Dockerfile
docker run -p 3000:3000 myapp # Run container
docker run -d --name myapp myapp  # Run in detached mode
docker ps                     # List running containers
docker ps -a                 # List all containers
docker stop myapp            # Stop container
docker rm myapp              # Remove container

# Docker Compose
docker-compose up            # Start all services
docker-compose up -d         # Start in detached mode
docker-compose down          # Stop all services
docker-compose build         # Build/rebuild services
docker-compose logs -f       # Follow logs
docker-compose exec app sh   # Shell into container

# Docker Compose Examples
# docker-compose.yml structure for multi-service apps
version: '3.8'
services:
  go-fiber:
    build: ./go-fiber-backend
    ports: ["3000:3000"]
  fastapi:
    build: ./fastapi-service
    ports: ["8000:8000"]
  react:
    build: ./react-frontend
    ports: ["3001:3000"]
  neo4j:
    image: neo4j:latest
    ports: ["7474:7474", "7687:7687"]
```

### Neo4j + Cypher Queries

```bash
# Neo4j Setup (Docker)
docker run -p7474:7474 -p7687:7687 -e NEO4J_AUTH=neo4j/password neo4j:latest
# Access at http://localhost:7474 (neo4j/password)

# Cypher Query Examples
# Create nodes
CREATE (p:Person {name: "John", age: 30})
CREATE (c:Company {name: "Tech Corp", industry: "Software"})

# Create relationships
MATCH (p:Person), (c:Company)
WHERE p.name = "John" AND c.name = "Tech Corp"
CREATE (p)-[:WORKS_FOR {since: "2020"}]->(c)

# Query patterns
MATCH (p:Person)-[:WORKS_FOR]->(c:Company)
RETURN p.name, c.name
MATCH (p:Person)-[r:WORKS_FOR]->(c:Company)
RETURN r.since, p.name

# Graph algorithms
CALL gds.graph.project('myGraph', 'Person', 'WORKS_FOR')
CALL gds.pageRank.stream('myGraph')

# Performance optimization
CREATE INDEX FOR (p:Person) ON p(name)
PROFILE MATCH (p:Person)-[:WORKS_FOR]->(c:Company) RETURN p.name, c.name
```

### Google Agent Development Kit (ADK)

```bash
# ADK Setup
export ADK_HOME=$HOME/adk
export PATH=$PATH:$ADK_HOME/bin:$ADK_HOME/tools

# Agent Project Creation
adk create agent --name my-agent --template basic
cd my-agent
adk dev                           # Development mode
adk build                         # Build agent
adk deploy                        # Deploy to production

# Agent Development
adk init                          # Initialize new agent project
adk add capability --name "text-processing"
adk test                          # Run agent tests
adk logs                          # View agent logs

# Agent Communication (A2A SDK)
adk a2a init                      # Initialize A2A communication
adk a2a connect --agent-id agent-b # Connect to another agent
```

### Agent-to-Agent (A2A) Communication SDK

```bash
# A2A SDK Setup
npm install @a2a/sdk              # Node.js A2A SDK
# OR
pip install a2a-sdk               # Python A2A SDK

# A2A Project Setup
a2a init my-a2a-project
cd my-a2a-project

# Agent Communication Patterns
# Message routing
a2a send --target agent-b --message '{"type": "request", "data": "value"}'

# Event subscription
a2a subscribe --event-type "agent-ready" --handler my-handler

# Service discovery
a2a discover --registry-url http://localhost:8080

# Testing A2A Communication
a2a test --scenario "two-agents-conversation"
a2a monitor --agents agent-a,agent-b
```

### JSON RPC

```bash
# JSON RPC Server Setup (Go)
go get -u github.com/gorilla/rpc

# JSON RPC Client Setup
# HTTP POST requests with JSON-RPC 2.0 format
curl -X POST http://localhost:3000/jsonrpc \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "subtract",
    "params": {"minuend": 42, "subtrahend": 23},
    "id": 1
  }'

# WebSocket JSON RPC
# Use wscat or similar tools for testing
npm install -g wscat
wscat -c ws://localhost:3000/jsonrpc-ws

# JSON RPC Python Example
# pip install jsonrpc-websocket
from jsonrpc_websocket import Server

server = Server('ws://localhost:3000/jsonrpc-ws')
result = server.subtract(minuend=42, subtrahend=23)
```

### WebSocket Communication

```bash
# WebSocket Server Setup (Node.js)
npm install ws
# Create server.js with WebSocket implementation

# WebSocket Client Testing
npm install -g wscat
wscat -c ws://localhost:3000/ws

# WebSocket Go Server
go get -u github.com/gorilla/websocket

# WebSocket Commands
# Test connection
echo '{"type": "ping"}' | wscat -c ws://localhost:3000/ws

# Real-time communication patterns
# Pub/Sub over WebSocket
# Event streaming
# Live data updates

# Debugging WebSockets
# Chrome DevTools -> Network -> WS tab
# Check connection status, message flow
```

### Model Context Protocol (MCP)

```bash
# MCP Server Setup
npm init -y
npm install @modelcontextprotocol/sdk
npm install -D typescript @types/node

# Create MCP server
npx @modelcontextprotocol/server-puppeteer puppeteer-server.js

# MCP Client Integration
npm install mcp-client
# Connect to MCP servers for enhanced capabilities

# Development
npm run dev                              # Start MCP server
npm run build                            # Build for production
```

### Linux/Debian System Commands

```bash
# Package Management
sudo apt update && sudo apt upgrade     # Update system packages
sudo apt install docker.io docker-compose # Install Docker
sudo apt install nodejs npm             # Install Node.js
sudo apt install python3 python3-pip    # Install Python
sudo apt install golang-go              # Install Go

# Process Management
sudo systemctl start docker             # Start Docker service
sudo systemctl enable docker            # Enable Docker on boot
ps aux | grep node                      # Find Node.js processes
kill -9 $(lsof -ti:3000)                # Kill process on port 3000

# Network & Monitoring
netstat -tulpn | grep :3000             # Check port usage
sudo ss -tulpn | grep :8000             # Check port with ss
top -p $(pgrep node)                    # Monitor Node.js process
htop                                   # Interactive process viewer

# File System
du -sh /var/lib/docker                  # Check Docker disk usage
df -h                                   # Check disk space
free -h                                # Check memory usage
```

---

## 🎯 Hierarchical Project Templates

### Full-Stack Go + Python + React + Docker + Neo4j Template

```bash
# Project Structure
mkdir my-fullstack-app && cd my-fullstack-app
mkdir -p {go-fiber-backend,fastapi-service,react-frontend,shared-types,docs,docker}

# Docker Compose Setup
cat > docker-compose.yml << EOF
version: '3.8'
services:
  go-fiber:
    build: ./go-fiber-backend
    ports: ["3000:3000"]
    environment:
      - NEO4J_URI=bolt://neo4j:7687
      - FASTAPI_URL=http://fastapi:8000
    depends_on:
      - neo4j
      - fastapi
  
  fastapi:
    build: ./fastapi-service
    ports: ["8000:8000"]
    environment:
      - DATABASE_URL=postgresql://user:pass@postgres:5432/db
    depends_on:
      - postgres
  
  react:
    build: ./react-frontend
    ports: ["3001:3000"]
    depends_on:
      - go-fiber
  
  neo4j:
    image: neo4j:latest
    ports: ["7474:7474", "7687:7687"]
    environment:
      - NEO4J_AUTH=neo4j/password
    volumes:
      - neo4j_data:/data
  
  postgres:
    image: postgres:13
    environment:
      - POSTGRES_DB=app
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  neo4j_data:
  postgres_data:
EOF

# Go Fiber Backend
cd go-fiber-backend
go mod init github.com/user/my-fullstack-app/go-fiber-backend
# Add your main.go, routes, middleware, WebSocket support

# FastAPI Service  
cd ../fastapi-service
python -m venv venv && source venv/bin/activate
pip install fastapi uvicorn sqlalchemy json-rpc psycopg2-binary
# Add your app.py, models, endpoints, JSON RPC handlers

# React Frontend
cd ../react-frontend
npx create-react-app .
npm install @tailwindcss/postcss autoprefixer framer-motion axios
# Configure Tailwind and add components with animations
```

### Google Agent Development Kit + A2A Integration Template

```bash
# Agent-Based Architecture
mkdir agent-system && cd agent-system
mkdir -p {agents,communication,shared-schemas,adk-projects}

# Agent Communication Setup
cd agents
mkdir agent-a agent-b agent-coordinator

# Agent A (Text Processing)
cd agent-a
adk create agent --name "text-processor" --template text-processing
adk a2a enable --port 3001
adk add capability --name "nlp-processing"

# Agent B (Data Analysis)
cd ../agent-b
adk create agent --name "data-analyzer" --template data-analysis
adk a2a enable --port 3002
adk add capability --name "statistical-analysis"

# Shared Communication Schema
cd ../../shared-schemas
cat > agent-messages.json << EOF
{
  "messageTypes": {
    "TEXT_PROCESSING_REQUEST": {
      "text": "string",
      "priority": "enum[low,medium,high]",
      "agentId": "string"
    },
    "DATA_ANALYSIS_REQUEST": {
      "dataset": "string",
      "analysisType": "enum[descriptive,predictive]",
      "resultFormat": "enum[json,graph,report]"
    },
    "AGENT_RESPONSE": {
      "requestId": "string",
      "status": "enum[success,error]",
      "data": "object",
      "executionTime": "number"
    }
  }
}
EOF

# A2A Communication Setup
cd ../communication
npm init -y
npm install @a2a/sdk ws express
# Create A2A server and client implementations
```

### WebSocket + JSON RPC Full-Stack Template

```bash
# Real-time Communication Architecture
mkdir websocket-jsonrpc-app && cd websocket-jsonrpc-app
mkdir -p {realtime-backend,api-gateway,react-client,shared-protocols}

# Real-time Backend (Go Fiber + WebSocket)
cd realtime-backend
go mod init realtime-app
go get -u github.com/gofiber/fiber/v3
go get -u github.com/gorilla/websocket
go get -u github.com/gorilla/rpc
# Implement WebSocket server and JSON RPC handlers

# API Gateway (FastAPI)
cd ../api-gateway
python -m venv venv && source venv/bin/activate
pip install fastapi uvicorn websockets jsonrpc2
# Implement JSON RPC and WebSocket proxy

# React Client
cd ../react-client
npx create-react-app .
npm install framer-motion axios ws
# Implement real-time UI with WebSocket and JSON RPC

# Shared Protocols
cd ../shared-protocols
# Define message schemas, RPC interfaces, event patterns
```

---

## 🔄 Cross-Service Integration Commands

```bash
# Start all services with Docker Compose
docker-compose up -d

# Start services individually for development
# Terminal 1: Go Fiber Backend + WebSocket
cd go-fiber-backend && go run main.go

# Terminal 2: FastAPI Service + JSON RPC
cd fastapi-service && source venv/bin/activate && uvicorn app:app --reload

# Terminal 3: React Frontend + Framer Motion
cd react-frontend && npm start

# Terminal 4: Agent Development (ADK)
cd agent-system && adk dev --port 3001

# Service Communication Testing
curl http://localhost:3000/api/health           # Go Fiber health
curl http://localhost:8000/docs                # FastAPI docs
curl http://localhost:3000/api/agent/ping      # Agent communication

# WebSocket Testing
wscat -c ws://localhost:3000/ws
echo '{"type": "subscribe", "channel": "updates"}'

# JSON RPC Testing
curl -X POST http://localhost:8000/jsonrpc \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "method": "getStatus", "id": 1}'

# Graph Database Testing
curl -X POST http://localhost:3000/api/graph/query \
  -H "Content-Type: application/json" \
  -d '{"query": "MATCH (p:Person) RETURN p LIMIT 5"}'

# A2A Communication Testing
adk a2a test --scenario "agent-a-to-agent-b" --message "Hello Agent B"
```

---

## 📊 Development Workflows

### Architecture-First Development Pattern

```bash
# 1. Define System Architecture
mkdir system-design
touch system-design/architecture.md
# Document: components, data flow, integration points, scalability

# 2. Create Component Contracts
mkdir interfaces shared-schemas
# Define API contracts, message formats, data schemas
# Include ADK/A2A communication patterns

# 3. Implement Bottom-Up
# Start with shared schemas -> data layer -> services -> UI -> agents

# 4. Integration Points Testing
# Test each service integration before full system testing
# Test agent-to-agent communication early

# 5. Scale Testing
# Load test critical paths, test graph queries, verify WebSocket performance
# Test A2A message routing under load
```

### Daily Development Cycle

```bash
# Morning: Architecture Review
git pull && git status
# Review yesterday's work against architecture plan

# Feature Development
git checkout -b feature/agent-enabled-feature
# ... implement with service boundaries in mind ...
npm run test && go test ./... && pytest
# Test service integration, agent communication, not just unit tests

# Integration Testing
# Test Go <-> FastAPI <-> Neo4j <-> React <-> ADK flow
curl http://localhost:3000/api/integration-test
adk test --integration --services all

# Commit with Architecture Context
git commit -m "Add feature: [Component] - [Integration Point] - [Scale Consideration] - [Agent Impact]"
```

---

## 🚀 Performance & Scale Commands

```bash
# Go Performance
go test -bench=. -benchmem              # Benchmark tests
go tool pprof http://localhost:3000/debug/pprof/profile  # CPU profiling

# FastAPI Performance  
pip install pytest-benchmark
pytest --benchmark-only               # API performance testing

# React Performance + Framer Motion
npm run build -- --analyze            # Bundle size analysis
npm install react-perf                # Performance monitoring
# Test animation performance with 60fps target

# Neo4j Performance
# Check query performance in Neo4j Browser
# Use PROFILE and EXPLAIN for Cypher queries
PROFILE MATCH (p:Person)-[:WORKS_FOR]->(c:Company) RETURN p.name, c.name

# WebSocket Performance
# Test concurrent connections
ab -n 1000 -c 10 ws://localhost:3000/ws
# Monitor memory usage for long-running connections

# JSON RPC Performance
# Test RPC method execution times
curl -X POST http://localhost:8000/jsonrpc \
  -d '{"jsonrpc": "2.0", "method": "complexOperation", "id": 1}'

# Docker Performance
docker stats                           # Monitor container resource usage
docker system prune                    # Clean up unused resources

# ADK Performance
adk benchmark --agent-type text-processing
adk profile --agent-id agent-a --duration 300s
```

---

## 🔧 Debug Commands by Stack

```bash
# Go Fiber Debugging
curl http://localhost:3000/debug/pprof/   # Built-in profiling
go test -v -race ./...                   # Race condition detection

# FastAPI Debugging
curl http://localhost:8000/docs          # Interactive API docs
uvicorn app:app --log-level debug        # Verbose logging

# React Debugging + Framer Motion
npm run test -- --coverage --watchAll    # Watch mode with coverage
# React DevTools extension for component inspection
# Test Framer Motion animations in development mode

# WebSocket Debugging
# Chrome DevTools -> Network -> WS tab
# Check connection status, message flow, buffer sizes

# JSON RPC Debugging
curl -v -X POST http://localhost:8000/jsonrpc \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "method": "debugMethod", "id": 1}'

# Neo4j Debugging
# Use Neo4j Browser at http://localhost:7474
# Check query execution plans with EXPLAIN/PROFILE

# Docker Debugging
docker-compose logs -f [service-name]    # Follow service logs
docker-compose exec [service-name] sh    # Shell into container
docker inspect [container-id]            # Detailed container info

# ADK Debugging
adk logs --level debug                   # Agent development logs
adk test --verbose --trace              # Trace agent execution
adk debug --agent-id agent-a            # Debug specific agent

# A2A Communication Debugging
adk a2a monitor --agents all --verbose  # Monitor all agent communication
adk a2a logs --level debug              # A2A message debugging
```

---

## 🤖 Agent Development Focus

### Google Agent Development Kit Patterns

```bash
# Agent Development Lifecycle
adk init --name "my-smart-agent"        # Initialize agent project
adk add-capability "natural-language"    # Add capabilities
adk add-capability "data-processing"
adk add-capability "decision-making"

# Agent Training & Testing
adk train --dataset ./training-data      # Train agent models
adk validate --test-suite ./tests        # Validate agent performance
adk benchmark --metrics latency,accuracy # Performance benchmarking

# Agent Deployment
adk build --production                   # Build production agent
adk deploy --target cloud               # Deploy to cloud platform
adk monitor --real-time                 # Real-time monitoring
```

### Agent-to-Agent Communication Patterns

```bash
# A2A Communication Setup
adk a2a init                             # Initialize A2A framework
adk a2a register-agent --id agent-a      # Register agents
adk a2a discover --registry service      # Discover other agents

# Message Routing Patterns
# Request-Response
adk a2a send --target agent-b --request-type query --timeout 5000

# Pub-Sub Pattern
adk a2a subscribe --event "data-updated" --handler my-handler
adk a2a publish --event "data-updated" --data "{'status': 'updated'}"

# Event Streaming
adk a2a stream --agent agent-b --event-type status --callback stream-handler

# Agent Coordination
adk a2a coordinate --agents agent-a,agent-b,agent-c --workflow "data-processing-pipeline"
```

### Agent Integration with Full Stack

```bash
# Agent + Backend Integration
# Go Fiber with ADK
go get -u github.com/adk/golang-client
# Implement agent-aware middleware

# Agent + Frontend Integration
npm install @adk/react-client
# React components that communicate with agents

# Agent + Database Integration
# Agents can read/write to Neo4j for knowledge graph
# Agents can use graph patterns for decision making

# Agent + Real-time Communication
# Agents can publish to WebSocket channels
# Agents can respond to JSON RPC requests
```

---

**💡 Architecture-First Pro Tips:**
- Design interfaces before implementation, including agent communication contracts
- Test service boundaries and agent interactions early and often
- Consider scalability from day one, including agent coordination patterns
- Use shared schemas/types across services and agents
- Monitor integration points and agent communication performance
- Implement circuit breakers for agent-to-agent calls
- Plan for agent discovery and registration from the start

**Need full details?** This is your complete stack reference. Adapt commands based on your specific service architecture, agent coordination requirements, and scaling needs.