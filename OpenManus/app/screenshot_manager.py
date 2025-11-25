"""
Screenshot Manager for Browser-Vision Integration
Handles screenshot capture, storage, and automatic vision analysis
"""
import os
import base64
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
import asyncio
from ollama import AsyncClient

from app.config import WORKSPACE_ROOT

# Screenshot storage configuration
SCREENSHOT_DIR = WORKSPACE_ROOT / "screenshots"
SCREENSHOT_PREFIX = "webpage"

class ScreenshotManager:
    """Manages screenshots and vision analysis pipeline"""
    
    def __init__(self, ollama_host: str = "http://localhost:11434"):
        self.ollama_client = AsyncClient(host=ollama_host)
        self.screenshot_counter = 0
        self._ensure_screenshot_dir()
    
    def _ensure_screenshot_dir(self):
        """Create screenshot directory if it doesn't exist"""
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    
    def generate_screenshot_path(self, suffix: str = "") -> str:
        """
        Generate unique screenshot path
        
        Args:
            suffix: Optional suffix to add to filename
            
        Returns:
            Full path to screenshot file
        """
        self.screenshot_counter += 1
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{SCREENSHOT_PREFIX}_{timestamp}_{self.screenshot_counter:03d}"
        if suffix:
            filename += f"_{suffix}"
        filename += ".png"
        return str(SCREENSHOT_DIR / filename)
    
    async def save_screenshot(self, 
                            image_data: bytes, 
                            description: str = "") -> str:
        """
        Save screenshot to disk
        
        Args:
            image_data: Raw image bytes
            description: Optional description for filename
            
        Returns:
            Path to saved screenshot
        """
        screenshot_path = self.generate_screenshot_path(
            suffix=description.replace(" ", "_")[:30] if description else ""
        )
        
        with open(screenshot_path, 'wb') as f:
            f.write(image_data)
        
        print(f"📸 Screenshot saved: {screenshot_path}")
        return screenshot_path
    
    async def analyze_screenshot(self,
                                screenshot_path: str,
                                prompt: str = "Describe what you see in this webpage screenshot.",
                                image_data: Optional[bytes] = None) -> Dict[str, Any]:
        """
        Analyze screenshot using qwen3-vl:4b with enhanced overlay element recognition
        
        Args:
            screenshot_path: Path to screenshot file (for reference/fallback)
            prompt: Analysis prompt for vision model
            image_data: Optional raw bytes (avoids re-reading from disk)
            
        Returns:
            Dict with analysis results and metadata
        """
        try:
            print(f"🔍 Analyzing screenshot with qwen3-vl:4b...")
            print(f"   Path: {screenshot_path}")
            print(f"   Prompt: {prompt[:80]}...")
            
            # Enhanced prompt for overlay element recognition
            # UPDATED for v7 Overlay (Floating Shoulder Badges)
            enhanced_prompt = prompt
            if "numbered elements" not in prompt.lower() and "rango" not in prompt.lower():
                enhanced_prompt = (
                    f"{prompt} Pay attention to the interactive elements marked with "
                    f"outlined bounding boxes and numbered badges (e.g., '1', '2') "
                    f"floating to the right of elements like notification bubbles."
                )
            
            # Use provided bytes or read from disk
            if image_data:
                image_b64 = base64.b64encode(image_data).decode()
            else:
                with open(screenshot_path, 'rb') as f:
                    file_content = f.read()
                image_b64 = base64.b64encode(file_content).decode()
            
            print(f"🖼️ Sending {len(image_b64)} chars base64 image to vision model")
            
            # Call vision model with timeout
            try:
                response = await asyncio.wait_for(
                    self.ollama_client.chat(
                        model='qwen3-vl:4b',
                        messages=[{
                            'role': 'user',
                            'content': enhanced_prompt,
                            'images': [image_b64]
                        }]
                    ),
                    timeout=60.0  # 60 second timeout for vision processing
                )
            except asyncio.TimeoutError:
                print("❌ Vision analysis timed out after 60 seconds")
                return {
                    'success': False,
                    'screenshot_path': screenshot_path,
                    'error': 'Vision analysis timed out',
                    'timestamp': datetime.now().isoformat()
                }
            
            analysis = response.message.content
            
            print(f"✅ Vision analysis complete ({len(analysis)} chars)")
            # print(f"📝 Analysis preview: {analysis[:200]}...")
            
            # Check if overlay elements were detected
            overlay_detected = any(keyword in analysis.lower() for keyword in
                                  ['number', 'numbered', 'rango', 'overlay', 'badge', 'box', 'hint', 'element 1', 'element 2'])
            
            return {
                'success': True,
                'screenshot_path': screenshot_path,
                'prompt': enhanced_prompt,
                'analysis': analysis,
                'model': 'qwen3-vl:4b',
                'timestamp': datetime.now().isoformat(),
                'overlay_elements_detected': overlay_detected,
                'analysis_length': len(analysis)
            }
            
        except Exception as e:
            print(f"❌ Vision analysis failed: {e}")
            import traceback
            print(f"🔍 Stack trace: {traceback.format_exc()}")
            return {
                'success': False,
                'screenshot_path': screenshot_path,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def capture_and_analyze(self,
                                 image_data: bytes,
                                 description: str = "",
                                 analysis_prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        One-shot: Save screenshot and analyze it
        
        Args:
            image_data: Raw image bytes
            description: Description for filename
            analysis_prompt: Custom prompt for vision model
            
        Returns:
            Dict with screenshot path and analysis
        """
        # Save screenshot
        screenshot_path = await self.save_screenshot(image_data, description)
        
        # Analyze with vision model
        if analysis_prompt is None:
            analysis_prompt = f"Analyze this {description if description else 'webpage'} screenshot. Describe the layout, interactive elements, and content."
        
        # Pass image_data directly to avoid re-reading the file
        result = await self.analyze_screenshot(screenshot_path, analysis_prompt, image_data=image_data)
        return result


# Global instance
_screenshot_manager = None


def get_screenshot_manager() -> ScreenshotManager:
    """Get or create global screenshot manager instance"""
    global _screenshot_manager
    if _screenshot_manager is None:
        _screenshot_manager = ScreenshotManager()
    return _screenshot_manager
