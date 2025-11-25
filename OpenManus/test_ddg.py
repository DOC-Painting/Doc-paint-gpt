from duckduckgo_search import DDGS
import traceback

try:
    print("Attempting DDG search...")
    results = list(DDGS().text("test query", max_results=5))
    print(f"Found {len(results)} results")
    for res in results:
        print(f" - {res}")
    print("Success!")
except Exception as e:
    print(f"Error: {e}")
    traceback.print_exc()
