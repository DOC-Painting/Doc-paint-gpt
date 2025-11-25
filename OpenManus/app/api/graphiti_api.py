"""
Graphiti API Integration for FastAPI
Provides temporal knowledge graph capabilities through REST endpoints
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import os
import json
from datetime import datetime

try:
    from graphiti_core import Graphiti
    from graphiti_core.llm_client import OpenAIClient
    from graphiti_core.llm_client.config import LLMConfig
    GRAPHITI_AVAILABLE = True
except ImportError:
    GRAPHITI_AVAILABLE = False
    Graphiti = None
    OpenAIClient = None
    LLMConfig = None

from app.utils.logger import logger

# Pydantic models for API
class EpisodeRequest(BaseModel):
    name: str
    episode_body: str
    source: str
    source_description: Optional[str] = None
    reference_time: Optional[str] = None
    links: Optional[List[str]] = None

class SearchRequest(BaseModel):
    query: str
    limit: Optional[int] = 10
    center_node_uuid: Optional[str] = None

class EntityRequest(BaseModel):
    name: str
    entity_type: Optional[str] = None
    description: Optional[str] = None

class RelationshipRequest(BaseModel):
    from_entity: str
    to_entity: str
    relationship_type: str
    description: Optional[str] = None

class GraphitiResponse(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    message: Optional[str] = None
    error: Optional[str] = None

# Global Graphiti instance
_graphiti_instance = None


def _get_first_env_value(*keys: str) -> Optional[str]:
    """Return the first non-empty environment variable from the provided keys."""
    for key in keys:
        value = os.getenv(key)
        if value:
            return value
    return None

def get_graphiti():
    """Get or create Graphiti instance with Neo4j connection"""
    global _graphiti_instance
    
    if not GRAPHITI_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Graphiti not available. Install with: pip install graphiti-core"
        )
    
    if _graphiti_instance is None:
        try:
            # Use existing Neo4j credentials from config
            neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
            neo4j_user = os.getenv("NEO4J_USER", "neo4j")
            neo4j_password = os.getenv("NEO4J_PASSWORD")
            
            if not neo4j_password:
                raise HTTPException(
                    status_code=500,
                    detail="NEO4J_PASSWORD environment variable is required"
                )
            
            # Initialize LLM client for entity extraction
            # Try environment variables first, then fall back to OpenManus config
            llm_api_key = _get_first_env_value(
                "OPENAI_API_KEY",
                "OPENROUTER_API_KEY",
                "HF_API_KEY",
                "HUGGINGFACE_API_KEY"
            )

            # Load default LLM configuration from OpenManus config (deepseek/openai-compatible)
            from app.config import config
            default_llm = None
            try:
                # config.llm is a dict[str, LLMSettings]; use the "default" entry
                default_llm = config.llm.get("default")
            except Exception as cfg_err:
                logger.error(f"[33m[1m⚠️ Failed to read default LLM config for Graphiti: {cfg_err}[0m")

            # Fallback to config if no env var set
            if not llm_api_key and default_llm is not None:
                llm_api_key = default_llm.api_key
                logger.info("Using API key from config.llm['default'] for Graphiti")

            if not llm_api_key:
                raise HTTPException(
                    status_code=500,
                    detail=(
                        "LLM API key is required for Graphiti. Set one of: "
                        "OPENAI_API_KEY, OPENROUTER_API_KEY, HF_API_KEY, "
                        "HUGGINGFACE_API_KEY or configure in config file."
                    )
                )

            llm_base_url = _get_first_env_value(
                "OPENAI_API_BASE",
                "OPENROUTER_API_BASE",
                "HF_API_BASE",
                "HUGGINGFACE_API_BASE"
            )

            # Fallback to config for base URL
            if not llm_base_url and default_llm is not None:
                llm_base_url = default_llm.base_url
                logger.info("Using base URL from config.llm['default'] for Graphiti")

            llm_model = _get_first_env_value(
                "GRAPHITI_LLM_MODEL",
                "OPENROUTER_MODEL",
                "OPENAI_MODEL",
                "HF_MODEL",
                "HUGGINGFACE_MODEL"
            )

            # Fallback to config for model
            if not llm_model and default_llm is not None:
                llm_model = default_llm.model
                logger.info("Using model from config.llm['default'] for Graphiti")

            llm_temperature = _get_first_env_value("GRAPHITI_LLM_TEMPERATURE")
            temperature_value: Optional[float] = None
            if llm_temperature:
                try:
                    temperature_value = float(llm_temperature)
                except ValueError:
                    logger.warning("⚠️ Invalid GRAPHITI_LLM_TEMPERATURE value '%s', falling back to default.", llm_temperature)

            if LLMConfig is None:
                raise HTTPException(
                    status_code=500,
                    detail="Graphiti LLMConfig unavailable; ensure graphiti-core is installed."
                )

            # Ensure downstream OpenAI-compatible clients (inside graphiti-core) also see
            # credentials via standard environment variables. Some versions of the
            # OpenAI client ignore passed api_key and rely solely on env.
            if llm_api_key:
                os.environ.setdefault("OPENAI_API_KEY", llm_api_key)
            if llm_base_url:
                os.environ.setdefault("OPENAI_API_BASE", llm_base_url)
            if llm_model:
                os.environ.setdefault("OPENAI_MODEL", llm_model)

            llm_config = LLMConfig(
                api_key=llm_api_key,
                base_url=llm_base_url,
                model=llm_model,
                temperature=temperature_value if temperature_value is not None else LLMConfig.__init__.__defaults__[3],
            )

            llm_client = OpenAIClient(config=llm_config)
            
            _graphiti_instance = Graphiti(
                neo4j_uri,
                neo4j_user,
                neo4j_password,
                llm_client=llm_client
            )
            
            logger.info(f"✅ Graphiti connected to Neo4j at {neo4j_uri}")
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"❌ Graphiti initialization failed: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to initialize Graphiti: {str(e)}"
            )
    
    return _graphiti_instance

# Create API router (prefix will be added in api_server.py)
router = APIRouter()

@router.get("/health", response_model=GraphitiResponse)
async def health_check(graphiti: Graphiti = Depends(get_graphiti)):
    """Check Graphiti service health"""
    try:
        # Run a lightweight query to ensure the Neo4j driver is responsive
        session = graphiti.driver.session()  # type: ignore[attr-defined]
        try:
            await session.run("RETURN 1 AS ok")
        finally:
            await session.close()

        return GraphitiResponse(
            success=True,
            message="Graphiti service is healthy",
            data={"status": "connected"}
        )
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Graphiti health check failed: {str(e)}"
        )

@router.post("/episodes", response_model=GraphitiResponse)
async def add_episode(
    request: EpisodeRequest,
    graphiti: Graphiti = Depends(get_graphiti)
):
    """Add a new episode to the temporal knowledge graph"""
    try:
        # Graphiti calls are synchronous, not async
        result = graphiti.add_episode(
            name=request.name,
            episode_body=request.episode_body,
            source=request.source,
            source_description=request.source_description,
            reference_time=request.reference_time or datetime.now().isoformat(),
            links=request.links or []
        )
        
        return GraphitiResponse(
            success=True,
            message="Episode added successfully",
            data={"episode_uuid": result.get("uuid")}
        )
    except Exception as e:
        logger.error(f"❌ Failed to add episode: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to add episode: {str(e)}"
        )

@router.post("/search", response_model=GraphitiResponse)
async def search_episodes(
    request: SearchRequest,
    graphiti: Graphiti = Depends(get_graphiti)
):
    """Search episodes using semantic and graph-based search"""
    try:
        # Graphiti calls are synchronous, not async
        results = graphiti.search(
            query=request.query,
            limit=request.limit,
            center_node_uuid=request.center_node_uuid
        )
        
        return GraphitiResponse(
            success=True,
            message=f"Found {len(results)} results",
            data={"results": results}
        )
    except Exception as e:
        logger.error(f"❌ Search failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )

@router.get("/entities", response_model=GraphitiResponse)
async def get_entities(
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    limit: int = Query(50, description="Maximum number of entities to return"),
    graphiti: Graphiti = Depends(get_graphiti)
):
    """Get entities from the knowledge graph"""
    try:
        # Build Cypher query based on filters
        query = "MATCH (e:Entity) "
        if entity_type:
            query += f"WHERE e.type = '{entity_type}' "
        query += f"RETURN e.name as name, e.type as type, e.description as description LIMIT {limit}"
        
        # Graphiti driver calls are synchronous, not async
        result = graphiti.driver.run(query)
        entities = [dict(record) for record in result]
        
        return GraphitiResponse(
            success=True,
            message=f"Found {len(entities)} entities",
            data={"entities": entities}
        )
    except Exception as e:
        logger.error(f"❌ Failed to get entities: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get entities: {str(e)}"
        )

@router.post("/entities", response_model=GraphitiResponse)
async def add_entity(
    request: EntityRequest,
    graphiti: Graphiti = Depends(get_graphiti)
):
    """Add a new entity to the knowledge graph"""
    try:
        # Graphiti calls are synchronous, not async
        result = graphiti.add_entity(
            name=request.name,
            entity_type=request.entity_type,
            description=request.description
        )
        
        return GraphitiResponse(
            success=True,
            message="Entity added successfully",
            data={"entity_uuid": result.get("uuid")}
        )
    except Exception as e:
        logger.error(f"❌ Failed to add entity: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to add entity: {str(e)}"
        )

@router.post("/relationships", response_model=GraphitiResponse)
async def add_relationship(
    request: RelationshipRequest,
    graphiti: Graphiti = Depends(get_graphiti)
):
    """Add a relationship between entities"""
    try:
        # Graphiti calls are synchronous, not async
        result = graphiti.add_relationship(
            from_entity=request.from_entity,
            to_entity=request.to_entity,
            relationship_type=request.relationship_type,
            description=request.description
        )
        
        return GraphitiResponse(
            success=True,
            message="Relationship added successfully",
            data={"relationship_uuid": result.get("uuid")}
        )
    except Exception as e:
        logger.error(f"❌ Failed to add relationship: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to add relationship: {str(e)}"
        )

@router.get("/session/{session_id}", response_model=GraphitiResponse)
async def get_session_graph(
    session_id: str,
    graphiti: Graphiti = Depends(get_graphiti)
):
    """Get the knowledge graph for a specific research session"""
    try:
        # Query for all episodes related to this session
        query = """
        MATCH (e:Episode)
        WHERE e.name CONTAINS $session_id
        RETURN e.name as name, e.source as source, e.episode_body as body,
               e.created_at as timestamp
        ORDER BY e.created_at DESC
        """
        
        # Graphiti driver calls are synchronous, not async
        result = graphiti.driver.run(query, session_id=session_id)
        episodes = [dict(record) for record in result]
        
        return GraphitiResponse(
            success=True,
            message=f"Found {len(episodes)} episodes for session {session_id}",
            data={"session_id": session_id, "episodes": episodes}
        )
    except Exception as e:
        logger.error(f"❌ Failed to get session graph: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get session graph: {str(e)}"
        )

@router.delete("/episodes/{episode_uuid}", response_model=GraphitiResponse)
async def delete_episode(
    episode_uuid: str,
    graphiti: Graphiti = Depends(get_graphiti)
):
    """Delete an episode from the knowledge graph"""
    try:
        # Graphiti calls are synchronous, not async
        graphiti.delete_episode(episode_uuid)
        
        return GraphitiResponse(
            success=True,
            message=f"Episode {episode_uuid} deleted successfully"
        )
    except Exception as e:
        logger.error(f"❌ Failed to delete episode: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete episode: {str(e)}"
        )

# Research-specific endpoints
@router.post("/research/evidence", response_model=GraphitiResponse)
async def add_research_evidence(
    session_id: str,
    evidence_type: str,
    content: str,
    domain: Optional[str] = None,
    quality_score: Optional[float] = None,
    metadata: Optional[Dict[str, Any]] = None,
    graphiti: Graphiti = Depends(get_graphiti)
):
    """Add research evidence with automatic entity extraction"""
    try:
        # Build rich episode body with metadata
        episode_body = f"Evidence Type: {evidence_type}\n"
        episode_body += f"Content: {content}\n"
        if domain:
            episode_body += f"Domain: {domain}\n"
        if quality_score:
            episode_body += f"Quality Score: {quality_score}\n"
        if metadata:
            episode_body += f"Metadata: {json.dumps(metadata)}\n"
        
        # Graphiti calls are synchronous, not async
        result = graphiti.add_episode(
            name=f"research_{session_id}_{evidence_type}_{datetime.now().timestamp()}",
            episode_body=episode_body,
            source=evidence_type,
            source_description=f"Research evidence from {domain or 'unknown domain'}",
            reference_time=datetime.now().isoformat(),
            links=[session_id]
        )
        
        return GraphitiResponse(
            success=True,
            message="Research evidence added to knowledge graph",
            data={
                "episode_uuid": result.get("uuid"),
                "session_id": session_id,
                "evidence_type": evidence_type
            }
        )
    except Exception as e:
        logger.error(f"❌ Failed to add research evidence: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to add research evidence: {str(e)}"
        )

@router.get("/research/related", response_model=GraphitiResponse)
async def find_related_research(
    query: str,
    session_id: Optional[str] = None,
    limit: int = 10,
    graphiti: Graphiti = Depends(get_graphiti)
):
    """Find research related to a query across sessions"""
    try:
        # Enhance query with session context if provided
        search_query = query
        if session_id:
            search_query = f"{query} session:{session_id}"
        
        # Graphiti calls are synchronous, not async
        results = graphiti.search(
            query=search_query,
            limit=limit
        )
        
        return GraphitiResponse(
            success=True,
            message=f"Found {len(results)} related research items",
            data={
                "query": query,
                "results": results,
                "session_id": session_id
            }
        )
    except Exception as e:
        logger.error(f"❌ Research search failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Research search failed: {str(e)}"
        )