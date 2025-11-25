import asyncio
import logging
from app.tool.crawl4ai import Crawl4aiTool
from app.browser_service import get_browser_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_shared_connection():
    print("🚀 Starting shared connection test...")
    
    # 1. Initialize Browser Service (simulating the agent's browser)
    print("\n1️⃣ Initializing Browser Service...")
    browser_service = get_browser_service()
    success = await browser_service.initialize()
    
    if not success:
        print("❌ Failed to initialize browser service")
        return
    
    print("✅ Browser Service initialized")
    
    # Navigate to a test page to ensure we have an active session
    print("\n2️⃣ Navigating to test page...")
    await browser_service.navigate("https://example.com")
    print(f"✅ Navigated to {browser_service.page.url}")
    
    # 2. Run Crawl4AI (simulating extraction tool)
    print("\n3️⃣ Running Crawl4AI extraction...")
    crawl_tool = Crawl4aiTool()
    
    # We'll try to extract content from the same URL
    # The tool should now detect the running browser and use it
    result = await crawl_tool.execute(
        urls="https://example.com",
        bypass_cache=True
    )
    
    if result.error:
        print(f"❌ Crawl4AI failed: {result.error}")
    else:
        print("✅ Crawl4AI success!")
        print(f"📄 Output preview:\n{result.output[:200]}...")
        
    # 3. Verify Browser Service is still alive
    print("\n4️⃣ Verifying Browser Service is still active...")
    try:
        title = await browser_service.page.title()
        print(f"✅ Browser still active. Page title: {title}")
    except Exception as e:
        print(f"❌ Browser connection lost: {e}")

    # Cleanup
    # await browser_service.close()

if __name__ == "__main__":
    asyncio.run(test_shared_connection())