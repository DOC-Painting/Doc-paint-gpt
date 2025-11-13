"""
Visual Grounding - Screenshot with numbered element overlays.
Enables vision models to see AND reference specific UI elements.
"""
from typing import Dict, Any, List, Optional, Tuple
import base64
import io
import json
from datetime import datetime

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = ImageDraw = ImageFont = None

from app.logger import logger


class VisualGroundingAnnotator:
    """
    Creates annotated screenshots with numbered element overlays.
    Vision model can see the page AND know which number corresponds to which element.
    """
    
    def __init__(self):
        self.font_size = 14
        self.box_color = (0, 255, 0, 180)  # Green with transparency
        self.text_color = (255, 255, 255, 255)  # White
        self.text_bg_color = (0, 255, 0, 255)  # Solid green background
        
    async def create_annotated_screenshot(
        self,
        cdp_client,
        include_hidden: bool = False
    ) -> Dict[str, Any]:
        """
        Create screenshot with numbered overlays for all interactive elements.
        
        Returns:
        {
            "annotated_image": "base64_string",
            "element_map": {
                "1": {"uid": "...", "tag": "button", "text": "Submit", ...},
                "2": {"uid": "...", "tag": "input", "type": "text", ...}
            },
            "instructions": "Reference elements by their green numbers"
        }
        """
        if not Image or not ImageDraw:
            return {
                "error": "PIL/Pillow not installed. Run: pip install Pillow",
                "success": False
            }
        
        try:
            # Step 1: Take base screenshot
            screenshot_tool = cdp_client.tool_map.get("mcp_chrome-devtools_take_screenshot")
            if not screenshot_tool:
                return {"error": "Screenshot tool not available", "success": False}
            
            screenshot_result = await screenshot_tool.execute(fullPage=False, format="png")
            
            if screenshot_result.error:
                return {"error": screenshot_result.error, "success": False}
            
            # Screenshot comes as base64
            screenshot_b64 = screenshot_result.output
            if isinstance(screenshot_b64, str) and screenshot_b64.startswith("data:"):
                # Remove data URL prefix
                screenshot_b64 = screenshot_b64.split(",")[1]
            
            # Step 2: Get interactive elements with positions
            elements = await self._get_interactive_elements_with_positions(cdp_client)
            
            if not elements:
                return {
                    "annotated_image": screenshot_b64,
                    "element_map": {},
                    "message": "No interactive elements found",
                    "success": True
                }
            
            # Step 3: Annotate screenshot
            annotated_image_b64, element_map = await self._annotate_image(
                screenshot_b64,
                elements,
                include_hidden
            )
            
            return {
                "success": True,
                "annotated_image": annotated_image_b64,
                "element_map": element_map,
                "element_count": len(element_map),
                "instructions": "Reference elements by their green numbered labels. Example: 'Click element 5' or 'Fill element 12 with text'",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error creating annotated screenshot: {e}")
            return {"error": str(e), "success": False}
    
    async def _get_interactive_elements_with_positions(
        self,
        cdp_client
    ) -> List[Dict[str, Any]]:
        """
        Get all interactive elements with their screen positions.
        Uses evaluate_script to run JS in the browser.
        """
        eval_tool = cdp_client.tool_map.get("mcp_chrome-devtools_evaluate_script")
        if not eval_tool:
            return []
        
        # JavaScript to extract elements with positions
        js_code = """
        () => {
            const elements = [];
            const selectors = [
                'button',
                'a[href]',
                'input',
                'textarea',
                'select',
                '[role="button"]',
                '[onclick]',
                '[contenteditable="true"]'
            ];
            
            let index = 0;
            selectors.forEach(selector => {
                document.querySelectorAll(selector).forEach((el) => {
                    const rect = el.getBoundingClientRect();
                    const style = window.getComputedStyle(el);
                    
                    // Check if visible
                    const isVisible = rect.width > 0 && 
                                     rect.height > 0 && 
                                     style.visibility !== 'hidden' &&
                                     style.display !== 'none' &&
                                     rect.top < window.innerHeight &&
                                     rect.left < window.innerWidth;
                    
                    if (isVisible) {
                        index++;
                        elements.push({
                            index: index,
                            tag: el.tagName.toLowerCase(),
                            type: el.type || null,
                            id: el.id || null,
                            name: el.name || null,
                            text: el.textContent?.trim().substring(0, 50) || null,
                            value: el.value || null,
                            placeholder: el.placeholder || null,
                            ariaLabel: el.getAttribute('aria-label') || null,
                            href: el.href || null,
                            position: {
                                x: Math.round(rect.x),
                                y: Math.round(rect.y),
                                width: Math.round(rect.width),
                                height: Math.round(rect.height),
                                centerX: Math.round(rect.x + rect.width / 2),
                                centerY: Math.round(rect.y + rect.height / 2)
                            }
                        });
                    }
                });
            });
            
            return elements;
        }
        """
        
        result = await eval_tool.execute(function=js_code)
        
        if result.error:
            logger.error(f"Error getting elements: {result.error}")
            return []
        
        try:
            # Parse the result
            elements = json.loads(result.output) if isinstance(result.output, str) else result.output
            return elements if isinstance(elements, list) else []
        except:
            return []
    
    async def _annotate_image(
        self,
        image_b64: str,
        elements: List[Dict[str, Any]],
        include_hidden: bool
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Draw numbered boxes on screenshot for each element.
        Returns (annotated_image_b64, element_map)
        """
        # Decode base64 image
        image_data = base64.b64decode(image_b64)
        image = Image.open(io.BytesIO(image_data))
        
        # Convert to RGBA for transparency support
        if image.mode != 'RGBA':
            image = image.convert('RGBA')
        
        # Create overlay layer
        overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Try to load a font
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", self.font_size)
        except:
            try:
                font = ImageFont.truetype("arial.ttf", self.font_size)
            except:
                font = ImageFont.load_default()
        
        # Build element map
        element_map = {}
        
        for element in elements:
            index = element.get('index')
            pos = element.get('position', {})
            
            if not pos:
                continue
            
            x, y = pos.get('x', 0), pos.get('y', 0)
            width, height = pos.get('width', 0), pos.get('height', 0)
            
            # Skip tiny elements
            if width < 10 or height < 10:
                continue
            
            # Draw bounding box
            box_coords = [x, y, x + width, y + height]
            draw.rectangle(box_coords, outline=self.box_color[:3], width=2)
            
            # Draw label background
            label_text = str(index)
            label_bbox = draw.textbbox((x, y), label_text, font=font)
            label_width = label_bbox[2] - label_bbox[0] + 8
            label_height = label_bbox[3] - label_bbox[1] + 4
            
            # Position label at top-left of element
            label_x = x
            label_y = max(0, y - label_height - 2)
            
            # Draw label background
            draw.rectangle(
                [label_x, label_y, label_x + label_width, label_y + label_height],
                fill=self.text_bg_color
            )
            
            # Draw label text
            draw.text(
                (label_x + 4, label_y + 2),
                label_text,
                fill=self.text_color[:3],
                font=font
            )
            
            # Add to element map
            element_map[str(index)] = {
                "tag": element.get('tag'),
                "type": element.get('type'),
                "text": element.get('text'),
                "value": element.get('value'),
                "placeholder": element.get('placeholder'),
                "ariaLabel": element.get('ariaLabel'),
                "href": element.get('href'),
                "id": element.get('id'),
                "name": element.get('name'),
                "position": pos
            }
        
        # Composite overlay onto original image
        image = Image.alpha_composite(image, overlay)
        
        # Convert back to RGB for JPEG/PNG
        if image.mode == 'RGBA':
            background = Image.new('RGB', image.size, (255, 255, 255))
            background.paste(image, mask=image.split()[3])
            image = background
        
        # Encode back to base64
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        annotated_b64 = base64.b64encode(buffer.read()).decode('utf-8')
        
        return f"data:image/png;base64,{annotated_b64}", element_map


async def create_vision_context(
    cdp_client,
    include_snapshot: bool = True,
    include_screenshot: bool = True
) -> Dict[str, Any]:
    """
    Create comprehensive vision context combining:
    1. Annotated screenshot (visual grounding)
    2. Text snapshot (semantic structure)
    3. Element mapping (connect visual to semantic)
    
    Perfect for vision models to understand page both visually and semantically.
    """
    context = {
        "timestamp": datetime.now().isoformat(),
        "has_visual": False,
        "has_semantic": False
    }
    
    try:
        # Get visual grounding
        if include_screenshot:
            annotator = VisualGroundingAnnotator()
            visual_result = await annotator.create_annotated_screenshot(cdp_client)
            
            if visual_result.get("success"):
                context["visual"] = {
                    "annotated_image": visual_result["annotated_image"],
                    "element_map": visual_result["element_map"],
                    "element_count": visual_result["element_count"],
                    "instructions": visual_result["instructions"]
                }
                context["has_visual"] = True
        
        # Get semantic structure
        if include_snapshot:
            snapshot_tool = cdp_client.tool_map.get("mcp_chrome-devtools_take_snapshot")
            if snapshot_tool:
                snapshot_result = await snapshot_tool.execute(verbose=True)
                if not snapshot_result.error:
                    context["semantic"] = {
                        "snapshot": snapshot_result.output,
                        "description": "Full accessibility tree with semantic structure"
                    }
                    context["has_semantic"] = True
        
        # Add usage instructions
        context["usage_instructions"] = {
            "visual_mode": "Use numbered labels to reference elements. Example: 'Click element 5'",
            "semantic_mode": "Use UIDs from snapshot. Example: 'Click uid_abc123'",
            "hybrid_mode": "Cross-reference numbers with UIDs using element_map"
        }
        
        return context
        
    except Exception as e:
        logger.error(f"Error creating vision context: {e}")
        return {"error": str(e), "success": False}
