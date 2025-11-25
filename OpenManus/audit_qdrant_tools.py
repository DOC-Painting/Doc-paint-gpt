import asyncio
from qdrant_client import QdrantClient
from app.memory.tool_indexer import ToolIndexer

def list_qdrant_tools():
    client = QdrantClient(host="localhost", port=6333)
    collection_name = "openmanus_tools"
    
    try:
        # Fetch all points (limit 100 should be enough for now, or use scroll)
        # Using scroll to get everything
        points, _ = client.scroll(
            collection_name=collection_name,
            limit=100,
            with_payload=True,
            with_vectors=False
        )
        
        print(f"Found {len(points)} tools in Qdrant:")
        print(f"{'Tool Name':<30} | {'Module':<20} | {'UUID'}")
        print("-" * 80)
        
        tools = []
        for point in points:
            payload = point.payload
            name = payload.get("name", "Unknown")
            module = payload.get("module", "Unknown")
            uuid_str = payload.get("uuid", "Unknown")
            print(f"{name:<30} | {module:<20} | {uuid_str}")
            tools.append({"name": name, "module": module})
            
        return tools

    except Exception as e:
        print(f"Error fetching from Qdrant: {e}")
        return []

if __name__ == "__main__":
    list_qdrant_tools()
