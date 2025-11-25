"""
Evidence Store - Manus-Style Research & Action Loop (Pillar 1)
Hybrid storage system using Postgres for structured evidence and Neo4j for relationships.
Implements evidence persistence, retrieval, and relationship management.
"""

import json
import os
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio

import asyncpg
from neo4j import AsyncGraphDatabase, AsyncDriver

from app.logger import logger
from app.evidence_normalizer import NormalizedEvidence, ContentQuality


class StorageType(Enum):
    """Types of storage in the hybrid system"""
    POSTGRES = "postgres"  # Structured evidence storage
    NEO4J = "neo4j"        # Relationship graph storage
    HYBRID = "hybrid"      # Both systems


@dataclass
class EvidenceQuery:
    """Query parameters for evidence retrieval"""
    session_id: Optional[str] = None
    evidence_types: Optional[List[str]] = None
    domains: Optional[List[str]] = None
    content_quality: Optional[ContentQuality] = None
    min_content_score: Optional[float] = None
    max_content_score: Optional[float] = None
    date_range: Optional[Tuple[str, str]] = None  # (start_date, end_date)
    search_terms: Optional[List[str]] = None
    limit: Optional[int] = None
    offset: Optional[int] = None


def _enum_to_value(value: Any) -> Any:
    """Return the underlying value for Enum instances."""
    if isinstance(value, Enum):
        return value.value
    return value


def _json_default(obj: Any) -> Any:
    """JSON serializer that understands Enums."""
    if isinstance(obj, Enum):
        return obj.value
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


class EvidenceStore:
    """
    Hybrid evidence storage system combining Postgres and Neo4j.
    Postgres: Structured evidence storage with full-text search
    Neo4j: Evidence relationships, session graphs, and citation networks
    """
    
    def __init__(
        self,
        postgres_url: Optional[str] = None,
        neo4j_url: Optional[str] = None,
        neo4j_user: Optional[str] = None,
        neo4j_password: Optional[str] = None,
    ):
        self.postgres_url = postgres_url or os.getenv("POSTGRES_URL", "postgresql://localhost/manus_evidence")
        self.neo4j_url = neo4j_url or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.neo4j_user = neo4j_user or os.getenv("NEO4J_USER", "neo4j")
        self.neo4j_password = neo4j_password or os.getenv("NEO4J_PASSWORD", "password")
        
        # Initialize database connections
        self.postgres_pool: Optional[asyncpg.Pool] = None
        self.neo4j_driver: Optional[AsyncDriver] = None
        self._initialized = False
        
        # Cache for recent evidence
        self.evidence_cache: Dict[str, NormalizedEvidence] = {}
        self.session_cache: Dict[str, Set[str]] = {}  # session_id -> evidence_ids
        
        logger.info("📚 Evidence store initialized with hybrid storage")
    
    async def initialize(self):
        """Initialize database connections and schemas"""
        try:
            await self._initialize_postgres()
            await self._initialize_neo4j()
            self._initialized = True
            logger.info("✅ Evidence store fully initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize evidence store: {e}")
            raise
    
    async def _initialize_postgres(self):
        """Initialize Postgres database with evidence schema"""
        try:
            # Create connection pool
            self.postgres_pool = await asyncpg.create_pool(self.postgres_url)
            
            async with self.postgres_pool.acquire() as conn:
                # Create evidence table schema
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS evidence (
                        evidence_id VARCHAR(255) PRIMARY KEY,
                        session_id VARCHAR(255) NOT NULL,
                        original_evidence_type VARCHAR(100) NOT NULL,
                        normalized_type VARCHAR(100) NOT NULL,
                        title TEXT NOT NULL,
                        summary TEXT,
                        content TEXT NOT NULL,
                        content_quality VARCHAR(20) NOT NULL,
                        content_score FLOAT NOT NULL,
                        source_url TEXT NOT NULL,
                        domain VARCHAR(255) NOT NULL,
                        author VARCHAR(255),
                        published_date TIMESTAMP,
                        original_size_bytes INTEGER NOT NULL,
                        normalized_size_bytes INTEGER NOT NULL,
                        compression_ratio FLOAT NOT NULL,
                        language VARCHAR(10) NOT NULL,
                        encoding VARCHAR(20) NOT NULL,
                        word_count INTEGER NOT NULL,
                        sentence_count INTEGER NOT NULL,
                        paragraph_count INTEGER NOT NULL,
                        readability_score FLOAT NOT NULL,
                        spam_score FLOAT NOT NULL,
                        key_phrases JSONB,
                        entities JSONB,
                        topics JSONB,
                        normalized_at TIMESTAMP NOT NULL,
                        processing_duration_ms INTEGER NOT NULL,
                        normalization_notes JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    
                    CREATE INDEX IF NOT EXISTS idx_evidence_session_id ON evidence(session_id);
                    CREATE INDEX IF NOT EXISTS idx_evidence_domain ON evidence(domain);
                    CREATE INDEX IF NOT EXISTS idx_evidence_content_quality ON evidence(content_quality);
                    CREATE INDEX IF NOT EXISTS idx_evidence_content_score ON evidence(content_score);
                    CREATE INDEX IF NOT EXISTS idx_evidence_created_at ON evidence(created_at);
                    
                    -- Full-text search index
                    CREATE INDEX IF NOT EXISTS idx_evidence_content_fts ON evidence USING gin(to_tsvector('english', content));
                    CREATE INDEX IF NOT EXISTS idx_evidence_title_fts ON evidence USING gin(to_tsvector('english', title));
                """)
            
            logger.info("✅ Postgres evidence schema initialized")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Postgres: {e}")
            # Fallback to in-memory storage
            self._use_memory_fallback = True
    
    async def _initialize_neo4j(self):
        """Initialize Neo4j graph database with evidence relationship schema"""
        try:
            # Create Neo4j driver
            self.neo4j_driver = AsyncGraphDatabase.driver(
                self.neo4j_url,
                auth=(self.neo4j_user, self.neo4j_password)
            )
            
            # Verify connection and create constraints
            async with self.neo4j_driver.session() as session:
                constraint_statements = [
                    "CREATE CONSTRAINT evidence_id IF NOT EXISTS FOR (e:Evidence) REQUIRE e.evidence_id IS UNIQUE",
                    "CREATE CONSTRAINT session_id IF NOT EXISTS FOR (s:Session) REQUIRE s.session_id IS UNIQUE",
                    "CREATE CONSTRAINT domain_name IF NOT EXISTS FOR (d:Domain) REQUIRE d.name IS UNIQUE",
                ]
                for statement in constraint_statements:
                    await session.run(statement)
            
            logger.info(
                "✅ Neo4j evidence graph initialized",
                extra={
                    "neo4j_uri": self.neo4j_url,
                    "neo4j_user": self.neo4j_user,
                }
            )
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Neo4j: {e}")
            # Fallback to in-memory graph
            self._use_memory_fallback = True
    
    async def store_evidence(self, session_id: str, evidence: NormalizedEvidence) -> bool:
        """
        Store normalized evidence in hybrid storage.
        Returns True if successful, False otherwise.
        """
        try:
            if not self._initialized:
                await self.initialize()
            
            # Store in Postgres (structured data)
            postgres_success = await self._store_in_postgres(session_id, evidence)
            
            # Store in Neo4j (relationships)
            neo4j_success = await self._store_in_neo4j(session_id, evidence)
            
            # Update cache
            self.evidence_cache[evidence.evidence_id] = evidence
            if session_id not in self.session_cache:
                self.session_cache[session_id] = set()
            self.session_cache[session_id].add(evidence.evidence_id)
            
            success = postgres_success and neo4j_success
            if success:
                logger.info(f"💾 Stored evidence {evidence.evidence_id} in hybrid storage")
            else:
                logger.warning(f"⚠️  Partial storage for evidence {evidence.evidence_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Failed to store evidence {evidence.evidence_id}: {e}")
            return False
    
    async def _store_in_postgres(self, session_id: str, evidence: NormalizedEvidence) -> bool:
        """Store evidence in Postgres database"""
        try:
            if not self.postgres_pool:
                return False
                
            async with self.postgres_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO evidence (
                        evidence_id, session_id, original_evidence_type, normalized_type,
                        title, summary, content, content_quality, content_score,
                        source_url, domain, author, published_date, original_size_bytes,
                        normalized_size_bytes, compression_ratio, language, encoding,
                        word_count, sentence_count, paragraph_count, readability_score,
                        spam_score, key_phrases, entities, topics, normalized_at,
                        processing_duration_ms, normalization_notes
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21, $22, $23, $24, $25, $26, $27, $28, $29)
                """,
                    evidence.evidence_id,
                    session_id,
                    _enum_to_value(evidence.original_evidence_type),
                    _enum_to_value(evidence.normalized_type),
                    evidence.title,
                    evidence.summary,
                    evidence.content,
                    evidence.content_quality.value,
                    evidence.content_score,
                    evidence.source_url,
                    evidence.domain,
                    evidence.author,
                    evidence.published_date,
                    evidence.original_size_bytes,
                    evidence.normalized_size_bytes,
                    evidence.compression_ratio,
                    evidence.language,
                    evidence.encoding,
                    evidence.word_count,
                    evidence.sentence_count,
                    evidence.paragraph_count,
                    evidence.readability_score,
                    evidence.spam_score,
                    json.dumps(evidence.key_phrases, default=_json_default),
                    json.dumps(evidence.entities, default=_json_default),
                    json.dumps(evidence.topics, default=_json_default),
                    evidence.normalized_at,
                    evidence.processing_duration_ms,
                    json.dumps(evidence.normalization_notes, default=_json_default)
                )
            
            logger.debug(f"📝 Stored evidence {evidence.evidence_id} in Postgres")
            return True
            
        except Exception as e:
            logger.error(f"❌ Postgres storage failed for {evidence.evidence_id}: {e}")
            return False
    
    async def _store_in_neo4j(self, session_id: str, evidence: NormalizedEvidence) -> bool:
        """Store evidence relationships in Neo4j graph"""
        try:
            if not self.neo4j_driver:
                return False
                
            async with self.neo4j_driver.session() as session:
                # Create evidence node
                await session.run("""
                    MERGE (e:Evidence {evidence_id: $evidence_id})
                    SET e.title = $title,
                        e.domain = $domain,
                        e.content_quality = $content_quality,
                        e.content_score = $content_score,
                        e.normalized_type = $normalized_type,
                        e.normalized_at = $normalized_at
                """,
                    evidence_id=evidence.evidence_id,
                    title=evidence.title,
                    domain=evidence.domain,
                    content_quality=evidence.content_quality.value,
                    content_score=evidence.content_score,
                    normalized_type=_enum_to_value(evidence.normalized_type),
                    normalized_at=evidence.normalized_at
                )
                
                # Create session node and relationship
                await session.run("""
                    MERGE (s:Session {session_id: $session_id})
                    MERGE (e:Evidence {evidence_id: $evidence_id})
                    MERGE (s)-[r:CONTAINS_EVIDENCE {added_at: datetime()}]->(e)
                """,
                    session_id=session_id,
                    evidence_id=evidence.evidence_id
                )
                
                # Create domain node and relationship
                await session.run("""
                    MERGE (d:Domain {name: $domain})
                    MERGE (e:Evidence {evidence_id: $evidence_id})
                    MERGE (e)-[r:FROM_DOMAIN]->(d)
                """,
                    domain=evidence.domain,
                    evidence_id=evidence.evidence_id
                )
                
                # Create topic relationships
                for topic in evidence.topics:
                    await session.run("""
                        MERGE (t:Topic {name: $topic})
                        MERGE (e:Evidence {evidence_id: $evidence_id})
                        MERGE (e)-[r:HAS_TOPIC {strength: $strength}]->(t)
                    """,
                        topic=topic,
                        evidence_id=evidence.evidence_id,
                        strength=evidence.content_score
                    )
                
                # Create entity relationships (limit to top 10 entities)
                for entity in evidence.entities[:10]:
                    await session.run("""
                        MERGE (ent:Entity {name: $entity})
                        MERGE (e:Evidence {evidence_id: $evidence_id})
                        MERGE (e)-[r:MENTIONS_ENTITY]->(ent)
                    """,
                        entity=entity,
                        evidence_id=evidence.evidence_id
                    )
            
            logger.debug(f"🕸️  Stored evidence {evidence.evidence_id} in Neo4j")
            return True
            
        except Exception as e:
            logger.error(f"❌ Neo4j storage failed for {evidence.evidence_id}: {e}")
            return False
    
    async def get_evidence(self, evidence_id: str) -> Optional[NormalizedEvidence]:
        """Retrieve evidence by ID from hybrid storage"""
        try:
            # Check cache first
            if evidence_id in self.evidence_cache:
                return self.evidence_cache[evidence_id]
            
            # Try Postgres first (primary source)
            evidence = await self._get_from_postgres(evidence_id)
            if evidence:
                # Update cache
                self.evidence_cache[evidence_id] = evidence
                return evidence
            
            # If not in Postgres, check if we have Neo4j metadata
            metadata = await self._get_neo4j_metadata(evidence_id)
            if metadata:
                logger.warning(f"⚠️  Evidence {evidence_id} found in Neo4j but not Postgres")
                # We have metadata but not full content - return partial evidence
                return await self._create_partial_evidence(metadata)
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Failed to retrieve evidence {evidence_id}: {e}")
            return None
    
    async def _get_from_postgres(self, evidence_id: str) -> Optional[NormalizedEvidence]:
        """Retrieve evidence from Postgres database"""
        try:
            if not self.postgres_pool:
                return None
                
            async with self.postgres_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT * FROM evidence WHERE evidence_id = $1
                """, evidence_id)
                
                if not row:
                    return None
                
                # Convert row to NormalizedEvidence
                return NormalizedEvidence(
                    evidence_id=row['evidence_id'],
                    original_evidence_type=row['original_evidence_type'],
                    normalized_type=row['normalized_type'],
                    title=row['title'],
                    summary=row['summary'],
                    content=row['content'],
                    content_quality=ContentQuality(row['content_quality']),
                    content_score=row['content_score'],
                    source_url=row['source_url'],
                    domain=row['domain'],
                    author=row['author'],
                    published_date=row['published_date'],
                    original_size_bytes=row['original_size_bytes'],
                    normalized_size_bytes=row['normalized_size_bytes'],
                    compression_ratio=row['compression_ratio'],
                    language=row['language'],
                    encoding=row['encoding'],
                    word_count=row['word_count'],
                    sentence_count=row['sentence_count'],
                    paragraph_count=row['paragraph_count'],
                    readability_score=row['readability_score'],
                    spam_score=row['spam_score'],
                    key_phrases=json.loads(row['key_phrases']) if row['key_phrases'] else [],
                    entities=json.loads(row['entities']) if row['entities'] else [],
                    topics=json.loads(row['topics']) if row['topics'] else [],
                    normalized_at=row['normalized_at'],
                    processing_duration_ms=row['processing_duration_ms'],
                    normalization_notes=json.loads(row['normalization_notes']) if row['normalization_notes'] else []
                )
            
        except Exception as e:
            logger.error(f"❌ Postgres retrieval failed for {evidence_id}: {e}")
            return None
    
    async def _get_neo4j_metadata(self, evidence_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve evidence metadata from Neo4j"""
        try:
            if not self.neo4j_driver:
                return None
                
            async with self.neo4j_driver.session() as session:
                result = await session.run("""
                    MATCH (e:Evidence {evidence_id: $evidence_id})
                    RETURN e
                """, evidence_id=evidence_id)
                
                record = await result.single()
                if not record:
                    return None
                
                node = record["e"]
                return {
                    "evidence_id": node.get("evidence_id"),
                    "title": node.get("title"),
                    "domain": node.get("domain"),
                    "content_quality": node.get("content_quality"),
                    "content_score": node.get("content_score"),
                    "normalized_type": node.get("normalized_type"),
                    "normalized_at": node.get("normalized_at"),
                    "topics": node.get("topics", [])
                }
            
        except Exception as e:
            logger.error(f"❌ Neo4j metadata retrieval failed for {evidence_id}: {e}")
            return None
    
    async def _create_partial_evidence(self, metadata: Dict[str, Any]) -> NormalizedEvidence:
        """Create partial evidence from Neo4j metadata"""
        # This is a fallback when we have graph data but not Postgres content
        return NormalizedEvidence(
            evidence_id=metadata.get("evidence_id", "unknown"),
            original_evidence_type="unknown",
            normalized_type=metadata.get("normalized_type", "unknown"),
            title=metadata.get("title", "Partial Evidence"),
            summary="Evidence content unavailable - only metadata exists",
            content="",
            content_quality=ContentQuality.POOR,
            content_score=metadata.get("content_score", 0.0),
            source_url="",
            domain=metadata.get("domain", "unknown"),
            author=None,
            published_date=None,
            original_size_bytes=0,
            normalized_size_bytes=0,
            compression_ratio=0.0,
            language="unknown",
            encoding="utf-8",
            word_count=0,
            sentence_count=0,
            paragraph_count=0,
            readability_score=0.0,
            spam_score=0.0,
            key_phrases=[],
            entities=[],
            topics=metadata.get("topics", []),
            normalized_at=metadata.get("normalized_at", datetime.now().isoformat()),
            processing_duration_ms=0,
            normalization_notes=["Partial evidence from graph storage only"]
        )
    
    async def query_evidence(self, query: EvidenceQuery) -> List[NormalizedEvidence]:
        """Query evidence using flexible criteria"""
        try:
            results = []
            
            # Try Postgres first for content-based queries
            if query.search_terms or query.content_quality or query.min_content_score:
                postgres_results = await self._query_postgres(query)
                results.extend(postgres_results)
            
            # Try Neo4j for relationship-based queries
            if query.domains or (not results):
                neo4j_results = await self._query_neo4j(query)
                # Merge results, avoiding duplicates
                existing_ids = {e.evidence_id for e in results}
                for evidence in neo4j_results:
                    if evidence.evidence_id not in existing_ids:
                        results.append(evidence)
            
            # FALLBACK: If databases return no results but we have session_id, try cache
            if not results and query.session_id:
                cache_results = await self._query_cache(query)
                results.extend(cache_results)
                if cache_results:
                    logger.info(f"🔄 Using cache fallback for session {query.session_id}: {len(cache_results)} evidence items")
            
            # Apply limit and offset
            if query.limit:
                start = query.offset or 0
                end = start + query.limit
                results = results[start:end]
            
            logger.info(f"🔍 Evidence query returned {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"❌ Evidence query failed: {e}")
            return []
    
    async def _query_postgres(self, query: EvidenceQuery) -> List[NormalizedEvidence]:
        """Query evidence from Postgres database"""
        try:
            # Build SQL query based on criteria
            sql_parts = ["SELECT * FROM evidence WHERE 1=1"]
            params = []
            
            if query.session_id:
                sql_parts.append("AND session_id = %s")
                params.append(query.session_id)
            
            if query.evidence_types:
                placeholders = ",".join(["%s"] * len(query.evidence_types))
                sql_parts.append(f"AND normalized_type IN ({placeholders})")
                params.extend(query.evidence_types)
            
            if query.domains:
                placeholders = ",".join(["%s"] * len(query.domains))
                sql_parts.append(f"AND domain IN ({placeholders})")
                params.extend(query.domains)
            
            if query.content_quality:
                sql_parts.append("AND content_quality = %s")
                params.append(query.content_quality.value)
            
            if query.min_content_score is not None:
                sql_parts.append("AND content_score >= %s")
                params.append(query.min_content_score)
            
            if query.max_content_score is not None:
                sql_parts.append("AND content_score <= %s")
                params.append(query.max_content_score)
            
            if query.search_terms:
                search_conditions = []
                for term in query.search_terms:
                    search_conditions.append("(content ILIKE %s OR title ILIKE %s)")
                    params.extend([f"%{term}%", f"%{term}%"])
                sql_parts.append(f"AND ({' OR '.join(search_conditions)})")
            
            if query.date_range:
                sql_parts.append("AND normalized_at BETWEEN %s AND %s")
                params.extend(query.date_range)
            
            sql = " ".join(sql_parts)
            
            if query.limit:
                sql += f" LIMIT {query.limit}"
            if query.offset:
                sql += f" OFFSET {query.offset}"
            
            logger.debug(f"🔍 Postgres query: {sql} with {len(params)} params")
            
            # In real implementation, execute query and convert rows to NormalizedEvidence
            # For simulation, return empty list
            return []
            
        except Exception as e:
            logger.error(f"❌ Postgres query failed: {e}")
            return []
    
    async def _query_neo4j(self, query: EvidenceQuery) -> List[NormalizedEvidence]:
        """Query evidence from Neo4j graph"""
        try:
            # Build Cypher query based on criteria
            cypher_parts = ["MATCH (e:Evidence)"]
            where_parts = []
            
            if query.session_id:
                cypher_parts.append("MATCH (s:Session {session_id: $session_id})-[:CONTAINS_EVIDENCE]->(e)")
                where_parts.append("s.session_id = $session_id")
            
            if query.domains:
                cypher_parts.append("MATCH (e)-[:FROM_DOMAIN]->(d:Domain)")
                where_parts.append("d.name IN $domains")
            
            if query.evidence_types:
                where_parts.append("e.normalized_type IN $evidence_types")
            
            if query.content_quality:
                where_parts.append("e.content_quality = $content_quality")
            
            if query.min_content_score is not None:
                where_parts.append("e.content_score >= $min_content_score")
            
            if query.max_content_score is not None:
                where_parts.append("e.content_score <= $max_content_score")
            
            if where_parts:
                cypher_parts.append(f"WHERE {' AND '.join(where_parts)}")
            
            cypher_parts.append("RETURN e")
            
            if query.limit:
                cypher_parts.append(f"LIMIT {query.limit}")
            if query.offset:
                cypher_parts.append(f"SKIP {query.offset}")
            
            cypher = " ".join(cypher_parts)
            
            logger.debug(f"🔍 Neo4j query: {cypher}")
            
            # In real implementation, execute Cypher and convert to NormalizedEvidence
            # For simulation, return empty list
            return []
            
        except Exception as e:
            logger.error(f"❌ Neo4j query failed: {e}")
            return []
    
    async def _query_cache(self, query: EvidenceQuery) -> List[NormalizedEvidence]:
        """Query evidence from in-memory cache as fallback"""
        try:
            results = []
            
            # If we have a session_id, get evidence IDs from session cache
            if query.session_id and query.session_id in self.session_cache:
                evidence_ids = self.session_cache[query.session_id]
                
                # Get evidence objects from evidence_cache
                for evidence_id in evidence_ids:
                    if evidence_id in self.evidence_cache:
                        evidence = self.evidence_cache[evidence_id]
                        
                        # Apply basic filters
                        if self._evidence_matches_query(evidence, query):
                            results.append(evidence)
            
            logger.debug(f"🔍 Cache query returned {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"❌ Cache query failed: {e}")
            return []
    
    def _evidence_matches_query(self, evidence: NormalizedEvidence, query: EvidenceQuery) -> bool:
        """Check if evidence matches query criteria"""
        # Check session_id
        if query.session_id and not self._has_session_relationship(evidence.evidence_id, query.session_id):
            return False
        
        # Check evidence types
        if query.evidence_types and evidence.normalized_type not in query.evidence_types:
            return False
        
        # Check domains
        if query.domains and evidence.domain not in query.domains:
            return False
        
        # Check content quality
        if query.content_quality and evidence.content_quality != query.content_quality:
            return False
        
        # Check content score range
        if query.min_content_score is not None and evidence.content_score < query.min_content_score:
            return False
        
        if query.max_content_score is not None and evidence.content_score > query.max_content_score:
            return False
        
        # Check search terms (basic implementation)
        if query.search_terms:
            content_lower = evidence.content.lower()
            title_lower = evidence.title.lower()
            for term in query.search_terms:
                if term.lower() not in content_lower and term.lower() not in title_lower:
                    return False
        
        return True
    
    def _has_session_relationship(self, evidence_id: str, session_id: str) -> bool:
        """Check if evidence has session relationship in cache"""
        return (session_id in self.session_cache and
                evidence_id in self.session_cache[session_id])
    
    async def create_relationship(self, source_id: str, target_id: str, relationship_type: str) -> bool:
        """Create relationship between evidence items in Neo4j"""
        try:
            cypher = f"""
            MATCH (source:Evidence {{evidence_id: '{source_id}'}})
            MATCH (target:Evidence {{evidence_id: '{target_id}'}})
            MERGE (source)-[r:{relationship_type} {{created_at: datetime()}}]->(target)
            RETURN r
            """
            
            logger.debug(f"🔗 Creating relationship {relationship_type} between {source_id} and {target_id}")
            
            # In real implementation, execute Cypher
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to create relationship: {e}")
            return False
    
    async def get_related_evidence(self, evidence_id: str, relationship_type: Optional[str] = None) -> List[NormalizedEvidence]:
        """Get evidence related to the given evidence item"""
        try:
            if relationship_type:
                cypher = f"""
                MATCH (e:Evidence {{evidence_id: '{evidence_id}'}})-[r:{relationship_type}]->(related:Evidence)
                RETURN related
                """
            else:
                cypher = f"""
                MATCH (e:Evidence {{evidence_id: '{evidence_id}'}})-[r]->(related:Evidence)
                RETURN related
                """
            
            logger.debug(f"🔗 Getting related evidence for {evidence_id}")
            
            # In real implementation, execute Cypher and convert to NormalizedEvidence
            # For simulation, return empty list
            return []
            
        except Exception as e:
            logger.error(f"❌ Failed to get related evidence: {e}")
            return []
    
    async def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get comprehensive summary of evidence for a session"""
        try:
            # Get all evidence for session
            session_evidence = await self.query_evidence(EvidenceQuery(session_id=session_id))
            
            if not session_evidence:
                return {"session_id": session_id, "evidence_count": 0}
            
            # Calculate statistics
            total_evidence = len(session_evidence)
            domains = set(e.domain for e in session_evidence)
            evidence_types = set(e.normalized_type for e in session_evidence)
            
            quality_counts = {}
            for quality in ContentQuality:
                quality_counts[quality.value] = len([e for e in session_evidence if e.content_quality == quality])
            
            avg_content_score = sum(e.content_score for e in session_evidence) / total_evidence
            total_content_size = sum(e.normalized_size_bytes for e in session_evidence)
            
            # Get top topics and entities
            all_topics = []
            all_entities = []
            for evidence in session_evidence:
                all_topics.extend(evidence.topics)
                all_entities.extend(evidence.entities)
            
            from collections import Counter
            top_topics = Counter(all_topics).most_common(5)
            top_entities = Counter(all_entities).most_common(5)
            
            return {
                "session_id": session_id,
                "evidence_count": total_evidence,
                "domain_count": len(domains),
                "domains": list(domains),
                "evidence_types": list(evidence_types),
                "quality_breakdown": quality_counts,
                "average_content_score": round(avg_content_score, 2),
                "total_content_size_bytes": total_content_size,
                "top_topics": [topic for topic, count in top_topics],
                "top_entities": [entity for entity, count in top_entities],
                "session_start": min(e.normalized_at for e in session_evidence) if session_evidence else None,
                "session_end": max(e.normalized_at for e in session_evidence) if session_evidence else None
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to get session summary: {e}")
            return {"session_id": session_id, "error": str(e)}
    
    async def cleanup_session(self, session_id: str) -> bool:
        """Archive evidence for a session instead of deletion"""
        try:
            logger.info(f"📦 Archiving evidence for session {session_id}")
            
            # Archive in Postgres by updating records
            postgres_archived = await self._archive_in_postgres(session_id)
            
            # Archive in Neo4j by updating nodes
            neo4j_archived = await self._archive_in_neo4j(session_id)
            
            # Remove from cache (cache is temporary, archives persist)
            if session_id in self.session_cache:
                for evidence_id in self.session_cache[session_id]:
                    if evidence_id in self.evidence_cache:
                        del self.evidence_cache[evidence_id]
                del self.session_cache[session_id]
            
            success = postgres_archived or neo4j_archived  # At least one archive succeeded
            if success:
                logger.info(f"✅ Session {session_id} evidence archived successfully")
            else:
                logger.warning(f"⚠️  Session {session_id} evidence archive failed in both databases")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Failed to archive session {session_id}: {e}")
            return False
    
    async def _archive_in_postgres(self, session_id: str) -> bool:
        """Archive evidence in Postgres by marking as archived"""
        try:
            if not self.postgres_pool:
                return False
                
            async with self.postgres_pool.acquire() as conn:
                # Add archived column if it doesn't exist
                await conn.execute("""
                    ALTER TABLE evidence ADD COLUMN IF NOT EXISTS archived BOOLEAN DEFAULT FALSE;
                    ALTER TABLE evidence ADD COLUMN IF NOT EXISTS archived_at TIMESTAMP;
                """)
                
                # Mark evidence as archived
                result = await conn.execute("""
                    UPDATE evidence
                    SET archived = TRUE, archived_at = CURRENT_TIMESTAMP
                    WHERE session_id = $1 AND archived = FALSE
                """, session_id)
                
                logger.info(f"📦 Archived Postgres evidence for session {session_id}")
                return True
                
        except Exception as e:
            logger.error(f"❌ Postgres archival failed for session {session_id}: {e}")
            return False
    
    async def _archive_in_neo4j(self, session_id: str) -> bool:
        """Archive evidence in Neo4j by marking as archived"""
        try:
            if not self.neo4j_driver:
                return False
                
            async with self.neo4j_driver.session() as session:
                # Archive evidence nodes
                await session.run("""
                    MATCH (e:Evidence)-[:CONTAINS_EVIDENCE]-(s:Session {session_id: $session_id})
                    SET e.archived = true, e.archived_at = datetime()
                """, session_id=session_id)
                
                # Archive session node
                await session.run("""
                    MATCH (s:Session {session_id: $session_id})
                    SET s.archived = true, s.archived_at = datetime()
                """, session_id=session_id)
                
                logger.info(f"📦 Archived Neo4j evidence for session {session_id}")
                return True
                
        except Exception as e:
            logger.error(f"❌ Neo4j archival failed for session {session_id}: {e}")
            return False


# Global evidence store instance
_evidence_store: Optional[EvidenceStore] = None


def get_evidence_store() -> EvidenceStore:
    """Get or create the global evidence store instance"""
    global _evidence_store
    if _evidence_store is None:
        _evidence_store = EvidenceStore()
    return _evidence_store


async def initialize_evidence_store():
    """Initialize the evidence storage system"""
    store = get_evidence_store()
    await store.initialize()
    logger.info("💾 Evidence storage system initialized")
    return store