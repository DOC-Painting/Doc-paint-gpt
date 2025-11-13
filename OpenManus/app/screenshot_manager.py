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
                                prompt: str = "Describe what you see in this webpage screenshot. Focus on interactive elements, navigation, and content structure.") -> Dict[str, Any]:
        """
        Analyze screenshot using qwen3-vl:4b
        
        Args:
            screenshot_path: Path to screenshot file
            prompt: Analysis prompt for vision model
            
        Returns:
            Dict with analysis results and metadata
        """
        try:
            print(f"🔍 Analyzing screenshot with qwen3-vl:4b...")
            print(f"   Path: {screenshot_path}")
            print(f"   Prompt: {prompt[:80]}...")
            
            # Read image as base64
            with open(screenshot_path, 'rb') as f:
                image_data = f.read()
            image_b64 = base64.b64encode(image_data).decode()
            
            # Call vision model
            response = await self.ollama_client.chat(
                model='qwen3-vl:4b',
                messages=[{
                    'role': 'user',
                    'content': prompt,
                    'images': [image_b64]
                }]
            )
            
            analysis = response.message.content
            
            print(f"✅ Vision analysis complete ({len(analysis)} chars)")
            
            return {
                'success': True,
                'screenshot_path': screenshot_path,
                'prompt': prompt,
                'analysis': analysis,
                'model': 'qwen3-vl:4b',
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"❌ Vision analysis failed: {e}")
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
        
        result = await self.analyze_screenshot(screenshot_path, analysis_prompt)
        return result


# Global instance
_screenshot_manager = None

def get_screenshot_manager() -> ScreenshotManager:
    """Get or create global screenshot manager instance"""
    global _screenshot_manager
    if _screenshot_manager is None:
        _screenshot_manager = ScreenshotManager()
    return _screenshot_manager


# Example usage:
"""
from screenshot_manager import get_screenshot_manager

manager = get_screenshot_manager()

# Capture and analyze
result = await manager.capture_and_analyze(
    image_data=screenshot_bytes,
    description="homepage",
    analysis_prompt="What buttons can I click on this page?"
)

print(f"Analysis: {result['analysis']}")
"""
