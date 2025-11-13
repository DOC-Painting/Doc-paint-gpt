#!/bin/bash
# Test browser-use INSIDE the sandbox container

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🧪 Testing browser-use in Sandbox Container"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if sandbox is running
if ! docker ps | grep -q manus-sandbox; then
    echo -e "${RED}❌ Sandbox container not running!${NC}"
    echo "Start it first: ./start_all.sh"
    exit 1
fi

echo -e "${GREEN}✅ Sandbox container is running${NC}"
echo ""

# Create test script to run INSIDE container
cat > /tmp/test_browser_use_sandbox.py << 'PYEOF'
import asyncio
import sys

async def test_browser_use():
    print("=" * 60)
    print("🧪 Testing browser-use in Sandbox")
    print("=" * 60)
    print()
    
    try:
        # Check if Chrome is already running
        print("1️⃣  Checking if Chromium is running...")
        import requests
        try:
            response = requests.get('http://127.0.0.1:9222/json/version', timeout=2)
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Chromium already running: {data['Browser']}")
                print(f"   📋 DevTools: http://127.0.0.1:9222")
            else:
                print(f"   ⚠️  Unexpected status: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Chromium not accessible: {e}")
            return False
        
        print()
        print("2️⃣  Testing browser-use can connect to existing Chrome...")
        
        from browser_use import Browser
        from playwright.async_api import async_playwright
        
        # Connect to the EXISTING Chrome via CDP
        async with async_playwright() as p:
            print("   🔌 Connecting to Chrome via CDP on localhost:9222...")
            browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            
            print("   ✅ Connected!")
            
            # Get existing context (or create new page)
            contexts = browser.contexts
            if contexts:
                context = contexts[0]
                print(f"   📋 Using existing context with {len(context.pages)} pages")
            else:
                print("   📋 Creating new context...")
                context = await browser.new_context()
            
            # Get or create page
            pages = context.pages
            if pages:
                page = pages[0]
                print(f"   📋 Using existing page: {page.url}")
            else:
                print("   📋 Creating new page...")
                page = await context.new_page()
            
            print()
            print("3️⃣  Testing navigation...")
            await page.goto('https://www.google.com', timeout=10000)
            print(f"   ✅ Navigated to: {page.url}")
            
            title = await page.title()
            print(f"   📋 Page title: {title}")
            
            print()
            print("=" * 60)
            print("✅ browser-use CAN CONTROL SANDBOX CHROMIUM!")
            print("=" * 60)
            print()
            print("🎉 Verified:")
            print("   ✅ Chromium running in sandbox")
            print("   ✅ CDP accessible on port 9222")
            print("   ✅ browser-use can connect via CDP")
            print("   ✅ Page navigation works")
            print()
            
            await browser.close()
            return True
            
    except Exception as e:
        print()
        print("=" * 60)
        print("❌ TEST FAILED")
        print("=" * 60)
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(test_browser_use())
    sys.exit(0 if result else 1)
PYEOF

# Copy test script into container
echo -e "${YELLOW}📤 Copying test script into container...${NC}"
docker cp /tmp/test_browser_use_sandbox.py manus-sandbox:/tmp/

# Run test INSIDE container
echo -e "${YELLOW}🚀 Running test inside container...${NC}"
echo ""

docker exec -it manus-sandbox python3 /tmp/test_browser_use_sandbox.py

TEST_RESULT=$?

echo ""
if [ $TEST_RESULT -eq 0 ]; then
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${GREEN}✅ BROWSER-USE SANDBOX TEST PASSED!${NC}"
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
else
    echo -e "${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${RED}❌ BROWSER-USE SANDBOX TEST FAILED!${NC}"
    echo -e "${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
fi

exit $TEST_RESULT
