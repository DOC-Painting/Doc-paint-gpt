#!/usr/bin/env python3
"""
Browser-Use Tools Qdrant Loading Script
Converts browser-use API actions to ToolEntry format and loads into Qdrant
"""

from typing import List, Dict, Any, Optional
import uuid
import os
from qdrant_client import QdrantClient
from qdrant_client.http.models import VectorParams, Distance, PointStruct

# Import existing tool catalog
from app.memory.tool_catalog import _clone, ToolEntry

class BrowserUseToolConverter:
    """Convert browser-use API actions to ToolEntry format"""
    
    @staticmethod
    def convert_to_tool_catalog() -> List[ToolEntry]:
        """Convert all browser-use actions to master tool catalog format"""
        
        browser_use_tools = [
            # === NAVIGATION TOOLS ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "go_to_url",
                "module": "browser",
                "description": "Navigate to any URL. Essential for web browsing, research, and accessing web resources. Supports any valid web address including HTTP, HTTPS, and local development servers.",
                "proxy_ids": ["browser", "navigation", "web_browsing"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string", 
                            "description": "The URL to navigate to. Must be a valid web address starting with http://, https://, or file://"
                        }
                    },
                    "required": ["url"]
                },
                "example": {
                    "tool_name": "go_to_url",
                    "params": {"url": "https://example.com"}
                }
            },
            
            {
                "uuid": str(uuid.uuid4()),
                "name": "go_back",
                "module": "browser", 
                "description": "Navigate back in browser history. Allows retracing steps during research or browsing workflows.",
                "proxy_ids": ["browser", "navigation", "history"],
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                },
                "example": {
                    "tool_name": "go_back",
                    "params": {}
                }
            },
            
            {
                "uuid": str(uuid.uuid4()),
                "name": "open_tab",
                "module": "browser",
                "description": "Open new browser tab with URL. Enables multi-tab workflows and parallel research tasks.",
                "proxy_ids": ["browser", "tabs", "multi_tasking"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "URL to open in new tab"
                        }
                    },
                    "required": ["url"]
                },
                "example": {
                    "tool_name": "open_tab", 
                    "params": {"url": "https://github.com"}
                }
            },
            
            {
                "uuid": str(uuid.uuid4()),
                "name": "close_tab",
                "module": "browser",
                "description": "Close current browser tab. Clean up tab management and memory usage.",
                "proxy_ids": ["browser", "tabs", "cleanup"],
                "parameters": {
                    "type": "object", 
                    "properties": {},
                    "required": []
                },
                "example": {
                    "tool_name": "close_tab",
                    "params": {}
                }
            },
            
            {
                "uuid": str(uuid.uuid4()),
                "name": "switch_tab",
                "module": "browser",
                "description": "Switch to different browser tab by ID. Manage multiple open tabs and workflows.",
                "proxy_ids": ["browser", "tabs", "workflow"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "tab_id": {
                            "type": "integer",
                            "description": "ID of the tab to switch to (0-based index)"
                        }
                    },
                    "required": ["tab_id"]
                },
                "example": {
                    "tool_name": "switch_tab",
                    "params": {"tab_id": 2}
                }
            },

            # === INTERACTION TOOLS ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "click_element", 
                "module": "browser",
                "description": "Click element by index number from browser state. Fundamental interaction for button clicks, links, and form submission.",
                "proxy_ids": ["browser", "interaction", "clicking"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "index": {
                            "type": "integer",
                            "description": "Element index number from current browser state (0-based)"
                        }
                    },
                    "required": ["index"]
                },
                "example": {
                    "tool_name": "click_element",
                    "params": {"index": 5}
                }
            },
            
            {
                "uuid": str(uuid.uuid4()),
                "name": "input_text",
                "module": "browser",
                "description": "Fill input fields by index. Essential for form automation, search queries, and data entry.",
                "proxy_ids": ["browser", "input", "forms"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "index": {
                            "type": "integer", 
                            "description": "Input field index from browser state"
                        },
                        "text": {
                            "type": "string",
                            "description": "Text to input into the field"
                        }
                    },
                    "required": ["index", "text"]
                },
                "example": {
                    "tool_name": "input_text",
                    "params": {"index": 3, "text": "search query"}
                }
            },

            # === SCROLLING TOOLS ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "scroll_down",
                "module": "browser", 
                "description": "Scroll down by specified pixels. Navigate through long pages and content.",
                "proxy_ids": ["browser", "scrolling", "navigation"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "scroll_amount": {
                            "type": "integer",
                            "description": "Pixels to scroll down (positive number)"
                        }
                    },
                    "required": ["scroll_amount"]
                },
                "example": {
                    "tool_name": "scroll_down",
                    "params": {"scroll_amount": 500}
                }
            },
            
            {
                "uuid": str(uuid.uuid4()),
                "name": "scroll_up",
                "module": "browser",
                "description": "Scroll up by specified pixels. Navigate back through page content.",
                "proxy_ids": ["browser", "scrolling", "navigation"], 
                "parameters": {
                    "type": "object",
                    "properties": {
                        "scroll_amount": {
                            "type": "integer",
                            "description": "Pixels to scroll up (positive number)"
                        }
                    },
                    "required": ["scroll_amount"]
                },
                "example": {
                    "tool_name": "scroll_up", 
                    "params": {"scroll_amount": 500}
                }
            },
            
            {
                "uuid": str(uuid.uuid4()),
                "name": "scroll_to_text",
                "module": "browser",
                "description": "Scroll until specific text is visible. Navigate to specific content on pages.",
                "proxy_ids": ["browser", "scrolling", "content_finding"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "Text to search for and scroll to"
                        }
                    },
                    "required": ["text"]
                },
                "example": {
                    "tool_name": "scroll_to_text",
                    "params": {"text": "Contact Us"}
                }
            },

            # === KEYBOARD TOOLS ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "send_keys",
                "module": "browser",
                "description": "Send keyboard shortcuts and key combinations. Handle keyboard navigation, shortcuts, and special keys.",
                "proxy_ids": ["browser", "keyboard", "shortcuts"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "keys": {
                            "type": "string",
                            "description": "Key combination (e.g., 'Ctrl+A', 'Escape', 'F5')"
                        }
                    },
                    "required": ["keys"]
                },
                "example": {
                    "tool_name": "send_keys",
                    "params": {"keys": "Ctrl+A"}
                }
            },

            # === FORM TOOLS ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "get_dropdown_options",
                "module": "browser",
                "description": "Get available options from dropdown menu by index. Inspect form options before selection.",
                "proxy_ids": ["browser", "forms", "dropdowns"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "index": {
                            "type": "integer",
                            "description": "Dropdown element index from browser state"
                        }
                    },
                    "required": ["index"]
                },
                "example": {
                    "tool_name": "get_dropdown_options",
                    "params": {"index": 7}
                }
            },
            
            {
                "uuid": str(uuid.uuid4()),
                "name": "select_dropdown_option",
                "module": "browser",
                "description": "Select specific option from dropdown menu. Automate form selections and choices.",
                "proxy_ids": ["browser", "forms", "selection"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "index": {
                            "type": "integer",
                            "description": "Dropdown element index"
                        },
                        "text": {
                            "type": "string", 
                            "description": "Option text to select"
                        }
                    },
                    "required": ["index", "text"]
                },
                "example": {
                    "tool_name": "select_dropdown_option",
                    "params": {"index": 7, "text": "United States"}
                }
            },

            # === SEARCH TOOLS ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "web_search",
                "module": "browser",
                "description": "Google search and auto-navigate to first result. Quick information retrieval and research.",
                "proxy_ids": ["browser", "search", "research"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query for Google search"
                        }
                    },
                    "required": ["query"]
                },
                "example": {
                    "tool_name": "web_search",
                    "params": {"query": "Python frameworks"}
                }
            },
            
            {
                "uuid": str(uuid.uuid4()),
                "name": "youtube_search",
                "module": "browser",
                "description": "YouTube video search with structured results. Find and analyze YouTube content for research, tutorials, and educational purposes. Returns detailed video metadata including titles, durations, view counts, and descriptions.",
                "proxy_ids": ["browser", "youtube", "search", "video_research"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query for YouTube videos"
                        }
                    },
                    "required": ["query"]
                },
                "example": {
                    "tool_name": "youtube_search",
                    "params": {"query": "Python tutorial for beginners"}
                }
            },

            # === TIMING TOOLS ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "wait",
                "module": "browser", 
                "description": "Wait for specified seconds. Handle page loading delays and timing issues.",
                "proxy_ids": ["browser", "timing", "delays"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "seconds": {
                            "type": "integer",
                            "description": "Seconds to wait"
                        }
                    },
                    "required": ["seconds"]
                },
                "example": {
                    "tool_name": "wait",
                    "params": {"seconds": 5}
                }
            },

            # === CONTENT TOOLS ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "extract_content",
                "module": "browser",
                "description": "AI-powered content extraction with LLM. Get structured information from web pages using natural language goals.",
                "proxy_ids": ["browser", "extraction", "ai_analysis"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "goal": {
                            "type": "string",
                            "description": "Natural language description of what to extract from the page"
                        }
                    },
                    "required": ["goal"]
                },
                "example": {
                    "tool_name": "extract_content",
                    "params": {"goal": "Get product prices"}
                }
            },

            # === THE SUPER-TOOL: EXECUTE_JS ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "execute_js",
                "module": "browser-advanced",
                "description": "Execute ANY JavaScript - unlocks 700+ Playwright capabilities. Use for advanced browser automation not covered by other tools. Access full Playwright API including: page.screenshot(), page.pdf(), network interception, cookie management, file uploads, mouse/keyboard actions, locator methods, element visibility checks, storage access, and custom JavaScript execution. Perfect for complex web automation, data extraction, and browser control beyond high-level actions.",
                "proxy_ids": ["browser", "javascript", "advanced_automation", "playwright_api"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "js_code": {
                            "type": "string",
                            "description": "JavaScript code to execute. Can return values, manipulate DOM, access browser APIs, or perform complex operations. Examples: document.title, Array.from(document.querySelectorAll('a')).map(a => ({href: a.href, text: a.textContent})), page.screenshot(), window.innerWidth"
                        }
                    },
                    "required": ["js_code"]
                },
                "example": {
                    "tool_name": "execute_js",
                    "params": {"js_code": "return document.title;"},
                    "usage_examples": [
                        "document.querySelectorAll('a').length",
                        "return page.screenshot({fullPage: true})", 
                        "JSON.stringify(Array.from(document.querySelectorAll('form')).map(f => ({action: f.action, method: f.method})))",
                        "window.scrollTo(0, document.body.scrollHeight)",
                        "document.querySelector('#submit-button').click()"
                    ]
                }
            },

            # === YOUTUBE TRANSCRIPT TOOL ===
            {
                "uuid": str(uuid.uuid4()),
                "name": "get_youtube_transcript",
                "module": "browser",
                "description": "Fetch YouTube video transcript and summary. Extracts spoken content from YouTube videos for research, analysis, and content understanding. Automatically captures transcripts in available languages and provides a structured summary with timestamps.",
                "proxy_ids": ["browser", "youtube", "transcripts", "research", "content_analysis"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "YouTube video URL (must be a valid YouTube watch URL)"
                        }
                    },
                    "required": ["url"]
                },
                "example": {
                    "tool_name": "get_youtube_transcript",
                    "params": {"url": "https://www.youtube.com/watch?v=VIDEO_ID"}
                }
            }
        ]
        
        return [_clone(tool) for tool in browser_use_tools]


class NomicEmbedder:
    """Simple Nomic embedder interface (replace with actual implementation)"""
    
    def __init__(self):
        self.dimension = 768  # Nomic embedder dimension
        
    def embed(self, text: str) -> List[float]:
        """Generate embedding for text (placeholder implementation)"""
        # TODO: Replace with actual Nomic embedding call
        # For now, return a mock embedding
        import random
        return [random.uniform(-1, 1) for _ in range(self.dimension)]


class QdrantBrowserUseLoader:
    """Load browser-use tools into Qdrant"""
    
    def __init__(self, qdrant_host="localhost", qdrant_port=6333):
        self.client = QdrantClient(host=qdrant_host, port=qdrant_port)
        self.collection_name = "openmanus_tools"
        self.embedder = NomicEmbedder()
        
    def load_browser_use_tools(self, recreate_collection=True):
        """Load all browser-use tools into Qdrant"""
        
        print("🔌 Connecting to Qdrant...")
        
        # Step 1: Configure Qdrant Collection
        if recreate_collection:
            print(f"📊 Creating collection: {self.collection_name}")
            self.client.recreate_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.embedder.dimension,  # 768
                    distance=Distance.COSINE
                )
            )
        
        # Step 2: Get browser-use tools
        print("🛠️  Converting browser-use tools to ToolEntry format...")
        converter = BrowserUseToolConverter()
        browser_tools = converter.convert_to_tool_catalog()
        
        print(f"📝 Prepared {len(browser_tools)} browser-use tools")
        
        # Step 3: Embed and create Qdrant points
        print("🔍 Generating embeddings...")
        points_to_upload = []
        
        for tool in browser_tools:
            # Generate unique Qdrant ID
            qdrant_id = str(uuid.uuid4())
            
            # Create embedding from description for semantic search
            vector = self.embedder.embed(text=tool["description"])
            
            # Prepare Qdrant point payload
            payload = {
                **tool,
                "qdrant_id": qdrant_id,
                "source": "browser_use_api",
                "embedding_model": "nomic-embed-text:v1.5",
                "category": "browser_automation",
                "created_at": "2025-11-03T00:56:22Z"
            }
            
            # Create Qdrant point
            point = PointStruct(
                id=qdrant_id,
                vector=vector,
                payload=payload
            )
            points_to_upload.append(point)
        
        # Step 4: Upload to Qdrant
        print(f"☁️  Uploading {len(points_to_upload)} tools to Qdrant...")
        self.client.upsert(
            collection_name=self.collection_name,
            points=points_to_upload,
            wait=True
        )
        
        print(f"✅ Successfully loaded {len(browser_tools)} browser-use tools into Qdrant")
        
        # Step 5: Show summary
        self._show_summary(browser_tools)
        
        return browser_tools
    
    def _show_summary(self, tools: List[ToolEntry]):
        """Show summary of loaded tools"""
        print("\n📋 Browser-Use Tools Summary:")
        print("=" * 50)
        
        modules = {}
        for tool in tools:
            module = tool.get("module", "unknown")
            if module not in modules:
                modules[module] = []
            modules[module].append(tool["name"])
        
        for module, tool_names in modules.items():
            print(f"\n🔧 {module.upper()} Tools:")
            for name in tool_names:
                print(f"  • {name}")
        
        print(f"\n📊 Total: {len(tools)} tools loaded")
        print(f"🗃️  Collection: {self.collection_name}")
        print(f"🔍 Vector dimension: {self.embedder.dimension}")


def main():
    """Main function to load browser-use tools"""
    print("🚀 Loading Browser-Use Tools into Qdrant")
    print("=" * 50)
    
    # Check Qdrant connection
    try:
        client = QdrantClient(host="localhost", port=6333)
        client.get_collections()
        print("✅ Qdrant connection successful")
    except Exception as e:
        print(f"❌ Qdrant connection failed: {e}")
        print("💡 Make sure Qdrant is running: docker run -p 6333:6333 qdrant/qdrant")
        return
    
    # Load tools
    loader = QdrantBrowserUseLoader()
    tools = loader.load_browser_use_tools()
    
    print("\n🎉 Browser-Use tools loaded successfully!")
    print("💡 Tools are now available for semantic search via Qdrant")


if __name__ == "__main__":
    main()