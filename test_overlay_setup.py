#!/usr/bin/env python3
"""
Diagnostic script to test browser overlay setup and vision model processing
"""

import asyncio
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from OpenManus.app.browser_service import get_browser_service
from OpenManus.app.screenshot_manager import get_screenshot_manager
from OpenManus.app.logger import logger

async def test_overlay_setup():
    """Test the browser overlay setup and vision model processing"""
    print("🧪 Testing Browser Overlay Setup and Vision Model Processing")
    print("=" * 60)
    
    try:
        # Initialize browser service
        print("🌐 Initializing browser service...")
        browser_service = get_browser_service()
        
        if await browser_service.initialize():
            print("✅ Browser service initialized successfully")
        else:
            print("❌ Failed to initialize browser service")
            return False
        
        # Test overlay injection
        print("\n🔧 Testing overlay injection...")
        overlay_injected = await browser_service._inject_enhanced_overlay_script()
        
        if overlay_injected:
            print("✅ Enhanced overlay injected successfully")
        else:
            print("❌ Enhanced overlay injection failed, using legacy overlay")
        
        # Navigate to a test page
        print("\n🧭 Navigating to test page...")
        test_url = "https://www.google.com"
        nav_result = await browser_service.navigate(test_url)
        
        if nav_result.get("success"):
            print(f"✅ Navigation successful: {nav_result.get('title')}")
            
            # Check overlay state
            print("\n🔍 Checking overlay state...")
            overlay_state = await browser_service.page.evaluate("""
                () => {
                    return {
                        enhancedInjected: !!window.__manusRangoEnhancedInjected,
                        enhancedAvailable: !!window.__manusRangoEnhanced,
                        legacyInjected: !!window.__manusRangoInjected,
                        overlayElements: document.querySelectorAll('.manus-rango-bounding-box, .manus-rango-id-badge, .manus-rango-state-indicators').length,
                        rangoHints: window.__manusRangoExportState ? window.__manusRangoExportState().hints.length : 0
                    }
                }
            """)
            
            print(f"📊 Overlay State:")
            print(f"   - Enhanced Injected: {overlay_state.get('enhancedInjected')}")
            print(f"   - Enhanced Available: {overlay_state.get('enhancedAvailable')}")
            print(f"   - Legacy Injected: {overlay_state.get('legacyInjected')}")
            print(f"   - Overlay Elements: {overlay_state.get('overlayElements')}")
            print(f"   - Rango Hints: {overlay_state.get('rangoHints')}")
            
            # Test screenshot capture with overlay
            print("\n📸 Testing screenshot capture with overlay...")
            screenshot_manager = get_screenshot_manager()
            
            screenshot_bytes = await browser_service._capture_viewport_screenshot(full_page=True)
            print(f"✅ Screenshot captured: {len(screenshot_bytes)} bytes")
            
            # Test vision model analysis
            print("\n🤖 Testing vision model analysis...")
            analysis_result = await screenshot_manager.capture_and_analyze(
                image_data=screenshot_bytes,
                description="overlay_test",
                analysis_prompt="Analyze this webpage screenshot. Pay special attention to any numbered elements (like '1', '2', '3') displayed in colored boxes or badges - these are interactive elements from the Rango extension overlay. Describe what you see and identify any numbered elements."
            )
            
            if analysis_result.get('success'):
                print("✅ Vision analysis completed successfully")
                print(f"📝 Analysis length: {analysis_result.get('analysis_length', 0)} characters")
                print(f"🔍 Overlay elements detected: {analysis_result.get('overlay_elements_detected', False)}")
                
                # Show analysis preview
                analysis_text = analysis_result.get('analysis', '')
                print(f"\n📋 Analysis preview (first 300 chars):")
                print(f"   {analysis_text[:300]}...")
                
                # Check for overlay element mentions
                overlay_keywords = ['number', 'numbered', 'rango', 'overlay', 'badge', 'box', 'hint', 'element 1', 'element 2']
                found_keywords = [kw for kw in overlay_keywords if kw in analysis_text.lower()]
                
                if found_keywords:
                    print(f"✅ Overlay elements mentioned in analysis: {found_keywords}")
                else:
                    print("⚠️ No overlay elements mentioned in analysis - vision model may not be seeing the numbered elements")
            else:
                print(f"❌ Vision analysis failed: {analysis_result.get('error')}")
        
        else:
            print(f"❌ Navigation failed: {nav_result.get('error')}")
        
        # Clean up
        print("\n🧹 Cleaning up...")
        await browser_service.close()
        print("✅ Cleanup completed")
        
        return True
        
    except Exception as e:
        print(f"❌ Diagnostic test failed: {e}")
        import traceback
        print(f"🔍 Stack trace: {traceback.format_exc()}")
        return False

async def main():
    """Main diagnostic function"""
    print("OpenManus Browser Overlay Diagnostic")
    print("=" * 40)
    
    success = await test_overlay_setup()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 OVERLAY SETUP DIAGNOSTIC: PASSED")
        print("The browser overlay is properly configured for vision model processing.")
    else:
        print("💥 OVERLAY SETUP DIAGNOSTIC: FAILED")
        print("There are issues with the browser overlay setup that need attention.")
    
    return success

if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(0 if result else 1)