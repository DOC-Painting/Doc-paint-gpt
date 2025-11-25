import asyncio
import logging
from app.memory.tool_indexer import sync_tools_to_qdrant, search_tools_in_qdrant
from app.memory.tool_catalog import search_tools_by_description

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_sync_and_search():
    print("--- Testing Tool Sync ---")
    try:
        count = sync_tools_to_qdrant(reset=True)
        print(f"✅ Successfully synced {count} tools.")
    except Exception as e:
        print(f"❌ Sync failed: {e}")
        return

    print("\n--- Testing Direct Qdrant Search ---")
    try:
        results = search_tools_in_qdrant("browser automation", limit=1)
        if results:
            print(f"✅ Found {len(results)} tools directly via Qdrant.")
            print(f"   Top result: {results[0].get('name')}")
        else:
            print("⚠️ No results found via Qdrant (might be expected if no tools match or embedding issue).")
    except Exception as e:
        print(f"❌ Direct search failed: {e}")

    print("\n--- Testing Catalog Search (Integration) ---")
    try:
        # This should now use Qdrant internally
        results = search_tools_by_description("execute python code", limit=1)
        if results:
            print(f"✅ Found {len(results)} tools via catalog search.")
            print(f"   Top result: {results[0].get('name')}")
        else:
            print("⚠️ No results found via catalog.")
    except Exception as e:
        print(f"❌ Catalog search failed: {e}")

    print("\n--- Testing New Tools Search ---")
    new_tools_queries = {
        "zip project": "export_project",
        "youtube transcript": "youtube_transcript",
        "strategy planning": "planning_tool"
    }

    for query, expected_name in new_tools_queries.items():
        try:
            results = search_tools_by_description(query, limit=1)
            if results and results[0].get('name') == expected_name:
                print(f"✅ Found '{expected_name}' for query '{query}'.")
            else:
                found = results[0].get('name') if results else "None"
                print(f"⚠️ Query '{query}' returned '{found}', expected '{expected_name}'.")
        except Exception as e:
            print(f"❌ Search for '{query}' failed: {e}")

if __name__ == "__main__":
    test_sync_and_search()
