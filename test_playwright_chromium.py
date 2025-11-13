#!/usr/bin/env python3
"""
Test script to verify Playwright can launch Chromium with DevTools
Tests the exact configuration we'll use in the sandbox
"""

import asyncio
import sys
from playwright.async_api import async_playwright
import aiohttp

async def test_chromium_devtools():
    print("=" * 60)
    print("🧪 Testing Playwright + Chromium + DevTools")
    print("=" * 60)
    print()
    
    try:
        print("1️⃣  Launching Chromium via Playwright...")
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,
                args=[
                    '--remote-debugging-port=9222',
                    '--remote-debugging-address=0.0.0.0',
                    '--no-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-blink-features=AutomationControlled',
                    '--enable-gpu-rasterization',
                    '--enable-zero-copy',
                    '--enable-features=VulkanFromANGLE,DefaultANGLEVulkan',
                    '--use-gl=egl',
                    '--enable-accelerated-video-decode',
                    '--enable-accelerated-mjpeg-decode',
                    '--ignore-gpu-blocklist',
                    '--window-size=1280,720',
                    '--no-first-run',
                    '--no-default-browser-check'
                ]
            )
            print("   ✅ Chromium launched successfully")
            
            print()
            print("2️⃣  Creating test page...")
            page = await browser.new_page()
            await page.goto('about:blank')
            print("   ✅ Page created")
            
            print()
            print("3️⃣  Testing Chrome DevTools Protocol (CDP) on port 9222...")
            await asyncio.sleep(2)  # Give CDP time to start
            
            # Test CDP endpoint
            async with aiohttp.ClientSession() as session:
                try:
                    async with session.get('http://localhost:9222/json/version') as response:
                        if response.status == 200:
                            data = await response.json()
                            print("   ✅ Chrome DevTools is accessible!")
                            print(f"   📋 Browser: {data.get('Browser', 'N/A')}")
                            print(f"   📋 Protocol Version: {data.get('Protocol-Version', 'N/A')}")
                            print(f"   📋 WebSocket URL: {data.get('webSocketDebuggerUrl', 'N/A')}")
                        else:
                            print(f"   ❌ CDP returned status {response.status}")
                            return False
                except Exception as e:
                    print(f"   ❌ Failed to connect to CDP: {e}")
                    return False
            
            print()
            print("4️⃣  Testing browser navigation...")
            await page.goto('https://www.google.com')
            title = await page.title()
            print(f"   ✅ Successfully navigated to Google")
            print(f"   📋 Page title: {title}")
            
            print()
            print("5️⃣  Testing screenshot capability...")
            screenshot_path = '/tmp/test_screenshot.png'
            await page.screenshot(path=screenshot_path)
            print(f"   ✅ Screenshot saved to {screenshot_path}")
            
            print()
            print("=" * 60)
            print("✅ All tests PASSED!")
            print("=" * 60)
            print()
            print("🔧 Chrome DevTools available at: http://localhost:9222")
            print("📺 Test screenshot saved at: /tmp/test_screenshot.png")
            print()
            print("Press Ctrl+C to close the browser...")
            
            # Keep browser open for manual inspection
            try:
                await asyncio.Event().wait()
            except KeyboardInterrupt:
                print("\n👋 Closing browser...")
            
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
    print()
    print("📦 Requirements:")
    print("   - playwright installed (pip install playwright)")
    print("   - playwright install chromium (already done)")
    print("   - aiohttp installed (pip install aiohttp)")
    print()
    
    result = asyncio.run(test_chromium_devtools())
    sys.exit(0 if result else 1)
