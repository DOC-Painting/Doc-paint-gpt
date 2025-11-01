# MetaGPT Neo4j Memory Integration Guide

## 🎯 Overview

This guide explains how MetaGPT saves memories to Neo4j and creates a knowledge graph automatically as agents learn.

## 📊 How Memory is Saved in Neo4j

### Graph Structure

When MetaGPT runs with Neo4j memory enabled, it creates the following graph structure:

```
(Agent) -[:HAS_MEMORY]-> (Memory) -[:MENTIONS]-> (Knowledge)
```

### Node Types

1. **Agent Nodes**
   - Represents each MetaGPT role (Architect, Engineer, ProductManager, etc.)
   - Properties:
     - `role_id`: Unique identifier
     - `created_at`: When the agent was first created
     - `last_active`: Last time the agent was active
     - `memory_count`: Total number of memories

2. **Memory Nodes**
   - Stores individual messages/interactions
   - Properties:
     - `message_id`: Unique hash of the message
     - `content`: The actual message text
     - `role`: Role that created the message
     - `cause_by`: What action caused this message
     - `created_at`: Timestamp
     - `embedding`: Vector embedding for semantic search

3. **Knowledge Nodes**
   - Extracted entities and concepts from memories
   - Properties:
     - `topic`: The keyword/entity
     - `mention_count`: How many times mentioned
     - `confidence`: Confidence score (increases with mentions)
     - `created_at`: First mention
     - `updated_at`: Last mention

### Relationships

- **`HAS_MEMORY`**: Agent → Memory (when agent creates/receives a message)
- **`MENTIONS`**: Memory → Knowledge (when a message mentions an entity)

## 🚀 How to Enable Neo4j Memory

### Step 1: Start Neo4j

```bash
/home/thedoc/neo4j-community-5.26.5/bin/neo4j start
```

Verify it's running:
```bash
/home/thedoc/neo4j-community-5.26.5/bin/neo4j status
```

### Step 2: Configuration Already Set

Your `/home/thedoc/metagpt/config/config2.yaml` is already configured:

```yaml
# Neo4j connection (already configured)
neo4j:
  uri: "bolt://localhost:7687"
  username: "neo4j"
  password: "BumBleBtuna1011*"
  database: "neo4j"

# Long-term memory (already enabled)
role_zero:
  enable_longterm_memory: true
  memory_k: 500
  similarity_top_k: 10
  use_llm_ranker: true
```

### Step 3: Use Neo4j Memory Storage

To use the Neo4j memory storage instead of the default FAISS storage, you need to modify MetaGPT's memory initialization.

**Option A: Patch the memory module**

Create a file `/home/thedoc/metagpt/use_neo4j_memory.py`:

```python
#!/usr/bin/env python3
"""
Patch MetaGPT to use Neo4j memory storage
"""

import sys
from metagpt.memory.neo4j_memory_storage import Neo4jMemoryStorage
from metagpt.memory import longterm_memory

# Replace the default MemoryStorage with Neo4jMemoryStorage
longterm_memory.MemoryStorage = Neo4jMemoryStorage

print("✅ MetaGPT configured to use Neo4j memory storage")
```

Then import this before running MetaGPT:
```python
import use_neo4j_memory  # This patches MetaGPT to use Neo4j
from metagpt.software_company import generate_repo

# Now MetaGPT will use Neo4j for memory
repo = generate_repo("Create a calculator app")
```

**Option B: Direct usage in custom scripts**

```python
from metagpt.memory.neo4j_memory_storage import Neo4jMemoryStorage
from metagpt.config2 import Config

# Create Neo4j memory storage
config = Config.default()
memory = Neo4jMemoryStorage(config=config)

# Initialize for a specific agent
memory.recover_memory(role_id="architect_001")

# Add messages (happens automatically when agents interact)
from metagpt.schema import Message
msg = Message(content="Design a microservices architecture")
memory.add(msg)
```

## 📈 What Gets Automatically Created

As MetaGPT runs, the Neo4j memory system automatically:

1. **Creates Agent Nodes** - One for each role (Architect, Engineer, etc.)
2. **Stores Every Message** - As Memory nodes with full context
3. **Extracts Entities** - Automatically identifies keywords and creates Knowledge nodes
4. **Builds Relationships** - Links agents → memories → knowledge
5. **Tracks Confidence** - Knowledge confidence increases with repeated mentions
6. **Enables Semantic Search** - Stores embeddings for similarity search

## 🔍 Querying the Knowledge Graph

### View All Agents and Their Memories

```cypher
MATCH (a:Agent)-[:HAS_MEMORY]->(m:Memory)
RETURN a.role_id, count(m) as memory_count
ORDER BY memory_count DESC
```

### See What an Agent Knows

```cypher
MATCH (a:Agent {role_id: "architect_001"})-[:HAS_MEMORY]->(m:Memory)-[:MENTIONS]->(k:Knowledge)
RETURN k.topic, k.confidence, k.mention_count
ORDER BY k.confidence DESC
LIMIT 20
```

### Find Related Concepts

```cypher
MATCH (k1:Knowledge)<-[:MENTIONS]-(m:Memory)-[:MENTIONS]->(k2:Knowledge)
WHERE k1.topic = "microservices"
RETURN DISTINCT k2.topic, count(m) as co_occurrences
ORDER BY co_occurrences DESC
LIMIT 10
```

### Visualize Agent's Knowledge Graph

```cypher
MATCH path = (a:Agent {role_id: "architect_001"})-[:HAS_MEMORY]->(m:Memory)-[:MENTIONS]->(k:Knowledge)
WHERE k.confidence > 0.7
RETURN path
LIMIT 50
```

## 🎨 Visualization

Access Neo4j Browser at: http://localhost:7474

Run queries to visualize:
- Agent collaboration networks
- Knowledge evolution over time
- Concept relationships
- Memory patterns

## 🔧 Advanced Features

### Custom Entity Extraction

Enhance `_extract_and_link_entities()` in `neo4j_memory_storage.py` to use:
- Named Entity Recognition (NER)
- Custom domain-specific extractors
- LLM-based entity extraction

### Vector Similarity Search

The system stores embeddings - you can add vector similarity:
```python
# In search_similar(), use cosine similarity on embeddings
# Requires Neo4j with vector index support
```

### Memory Consolidation

Periodically merge similar memories:
```cypher
MATCH (m1:Memory), (m2:Memory)
WHERE m1.content CONTAINS m2.content AND m1 <> m2
// Merge logic here
```

## 📊 Monitoring

Check memory growth:
```cypher
MATCH (a:Agent)
RETURN a.role_id, a.memory_count, a.last_active
ORDER BY a.memory_count DESC
```

## 🎯 Benefits of Neo4j Memory

1. **Persistent Knowledge Graph** - Survives restarts
2. **Relationship Tracking** - See how concepts connect
3. **Confidence Scoring** - Learn what agents know well
4. **Semantic Search** - Find relevant memories by meaning
5. **Visualization** - See the knowledge graph grow
6. **Querying** - Ask complex questions about agent knowledge
7. **Scalability** - Handles millions of memories efficiently

## 🚨 Troubleshooting

**Neo4j connection failed:**
- Ensure Neo4j is running: `/home/thedoc/neo4j-community-5.26.5/bin/neo4j status`
- Check password in config matches Neo4j password
- Verify port 7687 is not blocked

**Memories not appearing:**
- Check logs for Neo4j connection errors
- Verify `enable_longterm_memory: true` in config
- Ensure the patch is applied before running MetaGPT

**Performance issues:**
- Create indexes: `CREATE INDEX FOR (m:Memory) ON (m.message_id)`
- Limit memory retrieval: Adjust `similarity_top_k` in config
- Clean old memories periodically

## 📚 Next Steps

1. Start Neo4j
2. Run MetaGPT with a simple task
3. Open Neo4j Browser and explore the graph
4. Query the knowledge that was created
5. Watch it grow as agents learn!

---

**Your Neo4j is at:** `/home/thedoc/neo4j-community-5.26.5/`
**Memory storage:** Automatic graph creation as agents interact
**Visualization:** http://localhost:7474 (after starting Neo4j)
