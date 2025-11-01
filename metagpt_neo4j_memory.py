#!/usr/bin/env python3
"""
MetaGPT Neo4j Memory Integration
Automatically creates nodes and entities in Neo4j as MetaGPT learns
"""

from neo4j import GraphDatabase
from typing import Dict, List, Any
import json
from datetime import datetime


class MetaGPTNeo4jMemory:
    """Integrates MetaGPT with Neo4j for persistent graph-based memory"""
    
    def __init__(self, uri: str, username: str, password: str, database: str = "neo4j"):
        """
        Initialize Neo4j connection
        
        Args:
            uri: Neo4j connection URI (e.g., "bolt://localhost:7687")
            username: Neo4j username
            password: Neo4j password
            database: Database name (default: "neo4j")
        """
        self.driver = GraphDatabase.driver(uri, auth=(username, password))
        self.database = database
        
    def close(self):
        """Close the Neo4j connection"""
        self.driver.close()
    
    def create_agent_node(self, agent_id: str, agent_type: str, properties: Dict[str, Any] = None):
        """
        Create an Agent node in Neo4j
        
        Args:
            agent_id: Unique identifier for the agent
            agent_type: Type of agent (e.g., "ProductManager", "Engineer", "Architect")
            properties: Additional properties for the agent
        """
        with self.driver.session(database=self.database) as session:
            props = properties or {}
            props.update({
                "agent_id": agent_id,
                "agent_type": agent_type,
                "created_at": datetime.now().isoformat()
            })
            
            query = """
            MERGE (a:Agent {agent_id: $agent_id})
            SET a += $properties
            SET a.agent_type = $agent_type
            SET a.updated_at = datetime()
            RETURN a
            """
            result = session.run(query, agent_id=agent_id, agent_type=agent_type, properties=props)
            return result.single()
    
    def create_memory_node(self, memory_id: str, content: str, memory_type: str, metadata: Dict[str, Any] = None):
        """
        Create a Memory node in Neo4j
        
        Args:
            memory_id: Unique identifier for the memory
            content: The actual memory content
            memory_type: Type of memory (e.g., "conversation", "task", "learning")
            metadata: Additional metadata for the memory
        """
        with self.driver.session(database=self.database) as session:
            props = metadata or {}
            props.update({
                "memory_id": memory_id,
                "content": content,
                "memory_type": memory_type,
                "created_at": datetime.now().isoformat()
            })
            
            query = """
            CREATE (m:Memory {memory_id: $memory_id})
            SET m += $properties
            RETURN m
            """
            result = session.run(query, memory_id=memory_id, properties=props)
            return result.single()
    
    def create_knowledge_node(self, knowledge_id: str, topic: str, content: str, confidence: float = 1.0):
        """
        Create a Knowledge node in Neo4j
        
        Args:
            knowledge_id: Unique identifier for the knowledge
            topic: Topic or category of the knowledge
            content: The knowledge content
            confidence: Confidence score (0.0 to 1.0)
        """
        with self.driver.session(database=self.database) as session:
            query = """
            MERGE (k:Knowledge {knowledge_id: $knowledge_id})
            SET k.topic = $topic
            SET k.content = $content
            SET k.confidence = $confidence
            SET k.created_at = datetime()
            SET k.updated_at = datetime()
            RETURN k
            """
            result = session.run(query, knowledge_id=knowledge_id, topic=topic, content=content, confidence=confidence)
            return result.single()
    
    def link_agent_to_memory(self, agent_id: str, memory_id: str, relationship_type: str = "HAS_MEMORY"):
        """
        Create a relationship between an Agent and a Memory
        
        Args:
            agent_id: Agent identifier
            memory_id: Memory identifier
            relationship_type: Type of relationship (default: "HAS_MEMORY")
        """
        with self.driver.session(database=self.database) as session:
            query = f"""
            MATCH (a:Agent {{agent_id: $agent_id}})
            MATCH (m:Memory {{memory_id: $memory_id}})
            MERGE (a)-[r:{relationship_type} {{created_at: datetime()}}]->(m)
            RETURN r
            """
            result = session.run(query, agent_id=agent_id, memory_id=memory_id)
            return result.single()
    
    def link_memory_to_knowledge(self, memory_id: str, knowledge_id: str, relationship_type: str = "CONTAINS"):
        """
        Create a relationship between a Memory and Knowledge
        
        Args:
            memory_id: Memory identifier
            knowledge_id: Knowledge identifier
            relationship_type: Type of relationship (default: "CONTAINS")
        """
        with self.driver.session(database=self.database) as session:
            query = f"""
            MATCH (m:Memory {{memory_id: $memory_id}})
            MATCH (k:Knowledge {{knowledge_id: $knowledge_id}})
            MERGE (m)-[r:{relationship_type} {{created_at: datetime()}}]->(k)
            RETURN r
            """
            result = session.run(query, memory_id=memory_id, knowledge_id=knowledge_id)
            return result.single()
    
    def get_agent_memories(self, agent_id: str, limit: int = 10) -> List[Dict]:
        """
        Retrieve memories for a specific agent
        
        Args:
            agent_id: Agent identifier
            limit: Maximum number of memories to retrieve
            
        Returns:
            List of memory dictionaries
        """
        with self.driver.session(database=self.database) as session:
            query = """
            MATCH (a:Agent {agent_id: $agent_id})-[:HAS_MEMORY]->(m:Memory)
            RETURN m
            ORDER BY m.created_at DESC
            LIMIT $limit
            """
            result = session.run(query, agent_id=agent_id, limit=limit)
            return [dict(record["m"]) for record in result]
    
    def search_knowledge(self, topic: str, min_confidence: float = 0.5) -> List[Dict]:
        """
        Search for knowledge by topic
        
        Args:
            topic: Topic to search for
            min_confidence: Minimum confidence threshold
            
        Returns:
            List of knowledge dictionaries
        """
        with self.driver.session(database=self.database) as session:
            query = """
            MATCH (k:Knowledge)
            WHERE k.topic CONTAINS $topic AND k.confidence >= $min_confidence
            RETURN k
            ORDER BY k.confidence DESC, k.updated_at DESC
            """
            result = session.run(query, topic=topic, min_confidence=min_confidence)
            return [dict(record["k"]) for record in result]


# Example usage
if __name__ == "__main__":
    # Initialize with your Neo4j credentials
    memory = MetaGPTNeo4jMemory(
        uri="bolt://localhost:7687",
        username="neo4j",
        password="your_password_here"  # Replace with your actual password
    )
    
    try:
        # Create an agent
        memory.create_agent_node(
            agent_id="architect_001",
            agent_type="Architect",
            properties={"name": "System Architect", "expertise": "software_design"}
        )
        
        # Create a memory
        memory.create_memory_node(
            memory_id="mem_001",
            content="Designed microservices architecture for e-commerce platform",
            memory_type="task",
            metadata={"project": "ecommerce", "status": "completed"}
        )
        
        # Link agent to memory
        memory.link_agent_to_memory("architect_001", "mem_001")
        
        # Create knowledge
        memory.create_knowledge_node(
            knowledge_id="know_001",
            topic="microservices",
            content="Microservices should be independently deployable and scalable",
            confidence=0.95
        )
        
        # Link memory to knowledge
        memory.link_memory_to_knowledge("mem_001", "know_001")
        
        print("✅ Successfully created nodes and relationships in Neo4j!")
        
        # Retrieve agent memories
        memories = memory.get_agent_memories("architect_001")
        print(f"\n📝 Agent memories: {len(memories)} found")
        
    finally:
        memory.close()
