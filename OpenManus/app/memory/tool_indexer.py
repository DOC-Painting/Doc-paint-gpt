import logging
import uuid
from typing import List, Dict, Any, Optional

from qdrant_client import QdrantClient, models
from fastembed import TextEmbedding

from app.config import config

logger = logging.getLogger(__name__)

# Constants
COLLECTION_NAME = "openmanus_tools"
VECTOR_SIZE = 768
EMBEDDING_MODEL = "nomic-ai/nomic-embed-text-v1.5"

class ToolIndexer:
    _instance = None
    _client: Optional[QdrantClient] = None
    _embedder: Optional[TextEmbedding] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ToolIndexer, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._client:
            self._initialize_client()
        if not self._embedder:
            self._initialize_embedder()

    def _initialize_client(self):
        """Initialize Qdrant client from config"""
        # Check if Qdrant is configured in app config, otherwise use default local
        # For now, we'll assume a local instance or environment variables if not in config
        # In a real scenario, we'd pull from config.qdrant_config
        
        # Default to local memory for testing if no URL provided
        # But for "hot-loading" we likely want a persistent server
        qdrant_url = "http://localhost:6333" 
        
        try:
            self._client = QdrantClient(url=qdrant_url)
            logger.info(f"Connected to Qdrant at {qdrant_url}")
        except Exception as e:
            logger.warning(f"Failed to connect to Qdrant: {e}")
            self._client = None

    def _initialize_embedder(self):
        """Initialize FastEmbed model"""
        try:
            self._embedder = TextEmbedding(model_name=EMBEDDING_MODEL)
            logger.info(f"Initialized FastEmbed with model {EMBEDDING_MODEL}")
        except Exception as e:
            logger.error(f"Failed to initialize embedder: {e}")
            self._embedder = None

    def sync_tools(self, reset: bool = False) -> int:
        """
        Sync tools from catalog to Qdrant.
        
        Args:
            reset: If True, recreate the collection.
            
        Returns:
            Count of tools indexed.
        """
        # Import here to avoid circular dependency
        import importlib
        import sys
        
        # Force reload of tool_catalog to pick up any changes (Hot-Loading)
        if 'app.memory.tool_catalog' in sys.modules:
            importlib.reload(sys.modules['app.memory.tool_catalog'])
            
        from app.memory.tool_catalog import get_all_tools

        if not self._client or not self._embedder:
            logger.error("Indexer not initialized properly")
            return 0

        tools = get_all_tools()
        if not tools:
            logger.warning("No tools found in catalog to sync")
            return 0

        # Check if collection exists
        collections = self._client.get_collections().collections
        exists = any(c.name == COLLECTION_NAME for c in collections)

        # Create collection if needed
        if reset or not exists:
            self._client.recreate_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=models.VectorParams(
                    size=VECTOR_SIZE,
                    distance=models.Distance.COSINE
                )
            )
            logger.info(f"Created collection {COLLECTION_NAME}")

        # Prepare points
        descriptions = [t.get("description", "") for t in tools]
        
        # Generate embeddings
        # FastEmbed returns a generator, convert to list
        embeddings = list(self._embedder.embed(descriptions))
        
        points = []
        for i, tool in enumerate(tools):
            # Ensure UUID
            tool_id = tool.get("uuid")
            if not tool_id:
                tool_id = str(uuid.uuid4())
                
            points.append(models.PointStruct(
                id=tool_id,
                vector=embeddings[i].tolist(),
                payload=tool
            ))

        # Upsert
        self._client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True
        )
        
        logger.info(f"Indexed {len(points)} tools to Qdrant")
        return len(points)

    def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for tools using semantic search.
        """
        if not self._client or not self._embedder:
            logger.warning("Qdrant client or embedder not initialized, skipping semantic search")
            return []

        try:
            # Check if collection exists
            collections = self._client.get_collections().collections
            exists = any(c.name == COLLECTION_NAME for c in collections)
            
            if not exists:
                logger.warning(f"Collection {COLLECTION_NAME} does not exist")
                return []

            # Embed query
            query_embedding = list(self._embedder.embed([query]))[0]

            # Search
            results = self._client.search(
                collection_name=COLLECTION_NAME,
                query_vector=query_embedding.tolist(),
                limit=limit
            )

            # Extract payloads
            tools = []
            for hit in results:
                if hit.payload:
                    tools.append(hit.payload)
            
            return tools

        except Exception as e:
            logger.error(f"Error searching tools in Qdrant: {e}")
            return []

def sync_tools_to_qdrant(reset: bool = False) -> int:
    """Public helper to sync tools"""
    indexer = ToolIndexer()
    return indexer.sync_tools(reset=reset)

def search_tools_in_qdrant(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Public helper to search tools"""
    indexer = ToolIndexer()
    return indexer.search(query, limit=limit)
