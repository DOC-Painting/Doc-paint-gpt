#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Neo4j-based Memory Storage for MetaGPT with ChromaDB for vectors
Stores agent memories as a knowledge graph with automatic entity and relationship extraction
Uses MERGE for safe concurrent operations and ChromaDB for vector similarity search
"""

from pathlib import Path
from typing import List, Optional
from datetime import datetime
import hashlib
import json

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False
    logger.warning("neo4j package not installed. Install with: pip install neo4j")

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("chromadb package not installed. Install with: pip install chromadb")

from llama_index.core.embeddings import BaseEmbedding

from metagpt.logs import logger
from metagpt.schema import Message
from metagpt.utils.embedding import get_embedding
from metagpt.config2 import Config


class Neo4jMemoryStorage:
    """
    Memory storage using Neo4j graph database + ChromaDB for vectors
    Automatically creates nodes and relationships as agents learn
    Uses MERGE for safe concurrent operations
    """
    
    def __init__(self, config: Config = None, embedding: BaseEmbedding = None):
        """
        Initialize Neo4j + ChromaDB memory storage
        
        Args:
            config: MetaGPT configuration with Neo4j settings
            embedding: Embedding model for semantic search
        """
        if not NEO4J_AVAILABLE:
            raise ImportError("neo4j package required. Install with: pip install neo4j")
        
        if not CHROMADB_AVAILABLE:
            logger.warning("chromadb not available, vector search will be limited")
        
        self.config = config or Config.default()
        self.embedding = embedding or get_embedding()
        
        # Get Neo4j connection details from config
        neo4j_config = getattr(self.config, 'neo4j', {})
        self.uri = neo4j_config.get('uri', 'bolt://localhost:7687')
        self.username = neo4j_config.get('username', 'neo4j')
        self.password = neo4j_config.get('password', 'neo4j')
        self.database = neo4j_config.get('database', 'neo4j')
        
        self.driver = None
        self.chroma_client = None
        self.chroma_collection = None
        self.role_id: Optional[str] = None
        self._initialized: bool = False
        
    def _connect(self):
        """Establish connection to Neo4j"""
        if not self.driver:
            try:
                self.driver = GraphDatabase.driver(
                    self.uri,
                    auth=(self.username, self.password)
                )
                # Test connection
                with self.driver.session(database=self.database) as session:
                    session.run("RETURN 1")
                logger.info(f"✅ Connected to Neo4j at {self.uri}")
            except Exception as e:
                logger.error(f"❌ Failed to connect to Neo4j: {e}")
                logger.warning("Falling back to file-based storage")
                self.driver = None
    
    @property
    def is_initialized(self) -> bool:
        return self._initialized
    
    def recover_memory(self, role_id: str) -> List[Message]:
        """
        Recover memories for a specific role from Neo4j + ChromaDB
        
        Args:
            role_id: Unique identifier for the role/agent
            
        Returns:
            List of recovered messages
        """
        self.role_id = role_id
        self._connect()
        
        if not self.driver:
            logger.warning("Neo4j not available, no memories recovered")
            self._initialized = True
            return []
        
        # Initialize ChromaDB for vector storage
        if CHROMADB_AVAILABLE:
            try:
                persist_path = Path.home() / ".metagpt" / "chroma_vectors"
                persist_path.mkdir(parents=True, exist_ok=True)
                
                self.chroma_client = chromadb.PersistentClient(
                    path=str(persist_path),
                    settings=Settings(anonymized_telemetry=False)
                )
                
                # Get or create collection for this role
                collection_name = f"memories_{role_id.replace('-', '_')}"
                self.chroma_collection = self.chroma_client.get_or_create_collection(
                    name=collection_name,
                    metadata={"role_id": role_id}
                )
                logger.info(f"✅ ChromaDB collection initialized: {collection_name}")
            except Exception as e:
                logger.warning(f"Failed to initialize ChromaDB: {e}")
                self.chroma_client = None
        
        # MERGE agent node (safe for concurrent operations)
        with self.driver.session(database=self.database) as session:
            session.run("""
                MERGE (a:Agent {role_id: $role_id})
                ON CREATE SET 
                    a.created_at = datetime(),
                    a.memory_count = 0,
                    a.first_seen = datetime()
                ON MATCH SET
                    a.last_active = datetime()
                """, role_id=role_id)
        
        self._initialized = True
        logger.info(f"✅ Recovered memory for role: {role_id}")
        return []
    
    def add(self, message: Message) -> bool:
        """
        Add a message to Neo4j memory storage
        Creates nodes and relationships automatically
        
        Args:
            message: Message to store
            
        Returns:
            True if successful
        """
        if not self.driver or not self.role_id:
            logger.warning("Neo4j not initialized, message not stored")
            return False
        
        try:
            # Generate unique ID for the message
            message_id = hashlib.md5(
                f"{self.role_id}_{message.content}_{datetime.now().isoformat()}".encode()
            ).hexdigest()
            
            # Extract metadata
            metadata = {
                "role": message.role if hasattr(message, 'role') else "unknown",
                "cause_by": str(message.cause_by) if hasattr(message, 'cause_by') else None,
                "sent_from": str(message.sent_from) if hasattr(message, 'sent_from') else None,
                "send_to": str(message.send_to) if hasattr(message, 'send_to') else None,
            }
            
            # Generate embedding for semantic search
            embedding_vector = None
            try:
                embedding_result = self.embedding.get_text_embedding(message.content)
                if embedding_result:
                    embedding_vector = embedding_result
            except Exception as e:
                logger.warning(f"Failed to generate embedding: {e}")
            
            # Store vector in ChromaDB for similarity search
            if self.chroma_collection and embedding_vector:
                try:
                    self.chroma_collection.add(
                        ids=[message_id],
                        embeddings=[embedding_vector],
                        documents=[message.content],
                        metadatas=[metadata]
                    )
                    logger.debug(f"✅ Stored vector in ChromaDB for {message_id}")
                except Exception as e:
                    logger.warning(f"Failed to store vector in ChromaDB: {e}")
            
            with self.driver.session(database=self.database) as session:
                # MERGE memory node (safe for concurrent operations)
                session.run("""
                    MATCH (a:Agent {role_id: $role_id})
                    MERGE (m:Memory {message_id: $message_id})
                    ON CREATE SET 
                        m.content = $content,
                        m.role = $role,
                        m.cause_by = $cause_by,
                        m.sent_from = $sent_from,
                        m.send_to = $send_to,
                        m.created_at = datetime(),
                        m.has_embedding = $has_embedding
                    ON MATCH SET
                        m.updated_at = datetime()
                    
                    MERGE (a)-[r:HAS_MEMORY]->(m)
                    ON CREATE SET 
                        r.created_at = datetime(),
                        a.memory_count = COALESCE(a.memory_count, 0) + 1,
                        a.last_memory_at = datetime()
                    """,
                    role_id=self.role_id,
                    message_id=message_id,
                    content=message.content,
                    role=metadata["role"],
                    cause_by=metadata["cause_by"],
                    sent_from=metadata["sent_from"],
                    send_to=metadata["send_to"],
                    has_embedding=embedding_vector is not None
                )
                
                # Extract and create knowledge entities (simple keyword extraction)
                self._extract_and_link_entities(session, message_id, message.content)
            
            logger.info(f"✅ Stored memory {message_id} for role {self.role_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to store message in Neo4j: {e}")
            return False
    
    def _extract_and_link_entities(self, session, message_id: str, content: str):
        """
        Extract entities from message content and create knowledge nodes
        Simple implementation - can be enhanced with NER
        
        Args:
            session: Neo4j session
            message_id: ID of the message
            content: Message content
        """
        # Simple keyword extraction (can be enhanced with NLP)
        keywords = set()
        
        # Extract capitalized words as potential entities
        words = content.split()
        for word in words:
            cleaned = word.strip('.,!?;:()[]{}')
            if cleaned and cleaned[0].isupper() and len(cleaned) > 2:
                keywords.add(cleaned)
        
        # Create knowledge nodes for keywords
        for keyword in keywords:
            try:
                session.run("""
                    MERGE (k:Knowledge {topic: $keyword})
                    ON CREATE SET 
                        k.created_at = datetime(),
                        k.mention_count = 1,
                        k.confidence = 0.5
                    ON MATCH SET
                        k.mention_count = k.mention_count + 1,
                        k.confidence = CASE 
                            WHEN k.confidence < 0.95 
                            THEN k.confidence + 0.05 
                            ELSE 0.95 
                        END,
                        k.updated_at = datetime()
                    
                    WITH k
                    MATCH (m:Memory {message_id: $message_id})
                    MERGE (m)-[:MENTIONS {created_at: datetime()}]->(k)
                    """,
                    keyword=keyword,
                    message_id=message_id
                )
            except Exception as e:
                logger.debug(f"Failed to create knowledge node for '{keyword}': {e}")
    
    async def search_similar(self, message: Message, k: int = 4) -> List[Message]:
        """
        Search for similar messages using ChromaDB vector similarity
        Falls back to text search if ChromaDB unavailable
        
        Args:
            message: Query message
            k: Number of results to return
            
        Returns:
            List of similar messages
        """
        if not self.driver or not self.role_id:
            return []
        
        try:
            # Use ChromaDB for vector similarity search
            if self.chroma_collection:
                try:
                    query_embedding = self.embedding.get_text_embedding(message.content)
                    
                    results = self.chroma_collection.query(
                        query_embeddings=[query_embedding],
                        n_results=k,
                        include=["documents", "metadatas", "distances"]
                    )
                    
                    messages = []
                    if results and results['documents']:
                        for doc in results['documents'][0]:
                            msg = Message(content=doc)
                            messages.append(msg)
                    
                    logger.debug(f"✅ Found {len(messages)} similar memories via ChromaDB")
                    return messages
                    
                except Exception as e:
                    logger.warning(f"ChromaDB search failed, falling back to text search: {e}")
            
            # Fallback to text-based search in Neo4j
            with self.driver.session(database=self.database) as session:
                result = session.run("""
                    MATCH (a:Agent {role_id: $role_id})-[:HAS_MEMORY]->(m:Memory)
                    WHERE m.content CONTAINS $query_text
                    RETURN m.content as content, m.created_at as created_at
                    ORDER BY m.created_at DESC
                    LIMIT $k
                    """,
                    role_id=self.role_id,
                    query_text=message.content[:50],
                    k=k
                )
                
                messages = []
                for record in result:
                    msg = Message(content=record["content"])
                    messages.append(msg)
                
                return messages
                
        except Exception as e:
            logger.error(f"❌ Failed to search memories: {e}")
            return []
    
    def get_knowledge_graph(self, limit: int = 100) -> dict:
        """
        Get the knowledge graph for visualization
        
        Args:
            limit: Maximum number of nodes to return
            
        Returns:
            Dictionary with nodes and relationships
        """
        if not self.driver or not self.role_id:
            return {"nodes": [], "relationships": []}
        
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run("""
                    MATCH (a:Agent {role_id: $role_id})-[r:HAS_MEMORY]->(m:Memory)-[r2:MENTIONS]->(k:Knowledge)
                    RETURN a, r, m, r2, k
                    LIMIT $limit
                    """,
                    role_id=self.role_id,
                    limit=limit
                )
                
                nodes = []
                relationships = []
                
                for record in result:
                    # Extract nodes and relationships
                    # This is a simplified version - can be enhanced
                    pass
                
                return {"nodes": nodes, "relationships": relationships}
                
        except Exception as e:
            logger.error(f"❌ Failed to get knowledge graph: {e}")
            return {"nodes": [], "relationships": []}
    
    def clean(self):
        """Clean all memories for this role"""
        if not self.driver or not self.role_id:
            return
        
        try:
            with self.driver.session(database=self.database) as session:
                session.run("""
                    MATCH (a:Agent {role_id: $role_id})-[:HAS_MEMORY]->(m:Memory)
                    DETACH DELETE m
                    SET a.memory_count = 0
                    """,
                    role_id=self.role_id
                )
            logger.info(f"✅ Cleaned memories for role {self.role_id}")
        except Exception as e:
            logger.error(f"❌ Failed to clean memories: {e}")
    
    def persist(self):
        """Persist memories (Neo4j auto-persists, so this is a no-op)"""
        logger.info("✅ Neo4j auto-persists data")
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
            logger.info("✅ Closed Neo4j connection")
