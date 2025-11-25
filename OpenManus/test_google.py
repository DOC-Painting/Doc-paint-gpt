from googlesearch import search
import traceback

try:
    print("Attempting Google search (advanced=False)...")
    results = list(search("test query", num_results=5, advanced=False))
    print(f"Found {len(results)} results")
    for res in results:
        print(f" - {res}")
    print("Success!")
except Exception as e:
    print(f"Error: {e}")
    traceback.print_exc()
