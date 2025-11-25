import asyncio
import json
from typing import Any, Dict, List, Optional

import re
import requests
from bs4 import BeautifulSoup
from metagpt.const import SERPER_API_KEY
from pydantic import BaseModel, ConfigDict, Field, model_validator
from tenacity import retry, stop_after_attempt, wait_exponential

from app.cache.research_cache import get_research_cache
from app.config import config
from app.logger import logger
from app import llm
from app.tool.base import BaseTool, ToolResult
from app.tool.search.baidu_search import BaiduSearchEngine
from app.tool.search.bing_search import BingSearchEngine
from app.tool.search.duckduckgo_search import DuckDuckGoSearchEngine
from app.tool.search.google_search import GoogleSearchEngine
from app.tool.search.base import SearchItem, WebSearchEngine


class SearchResult(BaseModel):
    """Represents a single search result returned by a search engine."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    position: int = Field(description="Position in search results")
    url: str = Field(description="URL of the search result")
    title: str = Field(default="", description="Title of the search result")
    description: str = Field(
        default="", description="Description or snippet of the search result"
    )
    source: str = Field(description="The search engine that provided this result")
    raw_content: Optional[str] = Field(
        default=None, description="Raw content from the search result page if available"
    )

    def __str__(self) -> str:
        """String representation of a search result."""
        return f"{self.title} ({self.url})"


class SearchMetadata(BaseModel):
    """Metadata about the search operation."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    total_results: int = Field(description="Total number of results found")
    language: str = Field(description="Language code used for the search")
    country: str = Field(description="Country code used for the search")


class SearchPromptSuggestion(BaseModel):
    """Represents a suggested search prompt awaiting user approval."""

    topic: str = Field(description="Focus area the prompt targets")
    prompt: str = Field(description="Exact query string the tool will execute once approved")
    rationale: str = Field(description="Why this prompt is recommended")


class SearchResponse(ToolResult):
    """Structured response from the web search tool, inheriting ToolResult."""

    query: str = Field(description="The search query that was executed")
    results: List[SearchResult] = Field(
        default_factory=list, description="List of search results"
    )
    metadata: Optional[SearchMetadata] = Field(
        default=None, description="Metadata about the search"
    )
    browser_state: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Browser state snapshot captured after navigating to a search result",
    )
    screenshot_b64: Optional[str] = Field(
        default=None,
        description="Base64 screenshot captured via Chrome DevTools after navigation",
    )
    suggested_prompts: Optional[List[SearchPromptSuggestion]] = Field(
        default=None,
        description="Candidate prompts for user approval before executing a real search",
    )

    @model_validator(mode="after")
    def populate_output(self) -> "SearchResponse":
        """Populate output or error fields based on search results."""
        if self.error:
            return self

        if self.suggested_prompts:
            lines = ["Proposed search prompts for approval:"]
            for idx, suggestion in enumerate(self.suggested_prompts, start=1):
                lines.extend(
                    [
                        f"\n{idx}. {suggestion.topic}",
                        f"   Prompt: {suggestion.prompt}",
                        f"   Rationale: {suggestion.rationale}",
                    ]
                )
            self.output = "\n".join(lines)
            return self

        result_text = [f"Search results for '{self.query}':"]

        for i, result in enumerate(self.results, 1):
            # Add title with position number
            title = result.title.strip() or "No title"
            result_text.append(f"\n{i}. {title}")

            # Add URL with proper indentation
            result_text.append(f"   URL: {result.url}")

            # Add description if available
            if result.description.strip():
                result_text.append(f"   Description: {result.description}")

            # Add content preview if available
            if result.raw_content:
                content_preview = result.raw_content[:1000].replace("\n", " ").strip()
                if len(result.raw_content) > 1000:
                    content_preview += "..."
                result_text.append(f"   Content: {content_preview}")

        # Add metadata at the bottom if available
        if self.metadata:
            result_text.extend(
                [
                    f"\nMetadata:",
                    f"- Total results: {self.metadata.total_results}",
                    f"- Language: {self.metadata.language}",
                    f"- Country: {self.metadata.country}",
                ]
            )

        if self.browser_state:
            summary = {
                "url": self.browser_state.get("url"),
                "title": self.browser_state.get("title"),
            }
            result_text.extend(
                [
                    "\nBrowser Context:",
                    f"- Navigated URL: {summary.get('url') or 'unknown'}",
                    f"- Page Title: {summary.get('title') or 'unknown'}",
                ]
            )

        if self.screenshot_b64:
            result_text.append("- Screenshot captured (base64 available in response)")

        self.output = "\n".join(result_text)
        return self


class WebContentFetcher:
    """Utility class for fetching web content."""

    @staticmethod
    async def fetch_content(url: str, timeout: int = 10) -> Optional[str]:
        """
        Fetch and extract the main content from a webpage.

        Args:
            url: The URL to fetch content from
            timeout: Request timeout in seconds

        Returns:
            Extracted text content or None if fetching fails
        """

        headers = {
            "WebSearch": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

        try:
            # Use asyncio to run requests in a thread pool
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: requests.get(url, headers=headers, timeout=timeout)
            )

            if response.status_code != 200:
                logger.warning(
                    f"Failed to fetch content from {url}: HTTP {response.status_code}"
                )
                return None

            # Parse HTML with BeautifulSoup
            soup = BeautifulSoup(response.text, "html.parser")

            # Remove script and style elements
            for script in soup(["script", "style", "header", "footer", "nav"]):
                script.extract()

            # Get text content
            text = soup.get_text(separator="\n", strip=True)

            # Clean up whitespace and limit size (100KB max)
            text = " ".join(text.split())
            return text[:10000] if text else None

        except Exception as e:
            logger.warning(f"Error fetching content from {url}: {e}")
            return None


class WebSearch(BaseTool):
    """Search the web for information using various search engines."""

    name: str = "web_search"
    description: str = """Search the web for real-time information about any topic.
    This tool returns comprehensive search results with relevant information, URLs, titles, and descriptions.
    If the primary search engine fails, it automatically falls back to alternative engines."""
    parameters: dict = {
        "type": "object",
        "properties": {
            "mode": {
                "type": "string",
                "enum": ["execute", "draft"],
                "default": "execute",
                "description": "When set to 'draft', returns proposed prompts for approval instead of executing a search.",
            },
            "query": {
                "type": "string",
                "description": "The search query to submit to the search engine when mode='execute'.",
            },
            "num_results": {
                "type": "integer",
                "description": "(optional) The number of search results to return. Default is 5.",
                "default": 5,
            },
            "lang": {
                "type": "string",
                "description": "(optional) Language code for search results (default: en).",
                "default": "en",
            },
            "country": {
                "type": "string",
                "description": "(optional) Country code for search results (default: us).",
                "default": "us",
            },
            "fetch_content": {
                "type": "boolean",
                "description": "(optional) Whether to fetch full content from result pages. Default is false.",
                "default": False,
            },
            "focus_topics": {
                "type": "array",
                "items": {"type": "string"},
                "description": "(optional) Topics used to generate search prompt suggestions when mode='draft'.",
            },
        },
        "required": [],
    }
    _search_engine: dict[str, WebSearchEngine] = {
        "google": GoogleSearchEngine(),
        "baidu": BaiduSearchEngine(),
        "duckduckgo": DuckDuckGoSearchEngine(),
        "bing": BingSearchEngine(),
    }
    content_fetcher: WebContentFetcher = WebContentFetcher()

    async def execute(
        self,
        query: Optional[str] = None,
        num_results: int = 5,
        lang: Optional[str] = None,
        country: Optional[str] = None,
        fetch_content: bool = False,
        mode: str = "execute",
        focus_topics: Optional[List[str]] = None,
    ) -> SearchResponse:
        """
        Execute a Web search and return detailed search results.

        Args:
            query: The search query to submit to the search engine
            num_results: The number of search results to return (default: 5)
            lang: Language code for search results (default from config)
            country: Country code for search results (default from config)
            fetch_content: Whether to fetch content from result pages (default: False)
            mode: 'execute' to run the search immediately, 'draft' to generate prompts for approval
            focus_topics: Optional topics to guide prompt generation in draft mode

        Returns:
            A structured response containing search results and metadata
        """
        mode = (mode or "execute").lower()

        if mode not in {"execute", "draft"}:
            return SearchResponse(
                query=query or "",
                error=f"Unsupported mode '{mode}'. Use 'execute' or 'draft'.",
            )

        if mode == "draft":
            suggestions = self._build_prompt_suggestions(focus_topics, query)
            return SearchResponse(
                query=query or "",
                suggested_prompts=suggestions,
            )

        # Get settings from config
        retry_delay = (
            getattr(config.search_config, "retry_delay", 60)
            if config.search_config
            else 60
        )
        max_retries = (
            getattr(config.search_config, "max_retries", 3)
            if config.search_config
            else 3
        )

        # Use config values for lang and country if not specified
        if not query:
            return SearchResponse(
                query="",
                error="Parameter 'query' is required when mode='execute'",
            )

        if lang is None:
            lang = (
                getattr(config.search_config, "lang", "en")
                if config.search_config
                else "en"
            )

        if country is None:
            country = (
                getattr(config.search_config, "country", "us")
                if config.search_config
                else "us"
            )

        search_params = {"lang": lang, "country": country}

        # Check Redis cache first
        cache = get_research_cache()
        cache_key_params = {"num_results": num_results, "lang": lang, "country": country, "fetch_content": fetch_content}
        cached_response = await cache.get_cached_search(query, search_engine="unified")
        
        if cached_response:
            logger.info(f"🎯 Using cached search results for: {query[:50]}...")
            return SearchResponse(**cached_response)
        
        logger.debug(f"❌ No cached results for: {query[:50]}..., performing fresh search")

        # Try searching with retries when all engines fail
        for retry_count in range(max_retries + 1):
            results = await self._try_all_engines(query, num_results, search_params)

            if results:
                # Fetch content if requested
                if fetch_content:
                    results = await self._fetch_content_for_results(results)

                # Return a successful structured response
                response = SearchResponse(
                    status="success",
                    query=query,
                    results=results,
                    metadata=SearchMetadata(
                        total_results=len(results),
                        language=lang,
                        country=country,
                    ),
                )
                
                # Cache successful search results (7 days TTL)
                try:
                    await cache.cache_search_results(
                        query=query,
                        results=response.model_dump(),
                        search_engine="unified",
                        ttl=3600 * 24 * 7  # 7 days
                    )
                    logger.info(f"💾 Cached search results for: {query[:50]}...")
                except Exception as e:
                    logger.warning(f"Failed to cache search results: {e}")
                
                return response

            if retry_count < max_retries:
                # All engines failed, wait and retry
                logger.warning(
                    f"All search engines failed. Waiting {retry_delay} seconds before retry {retry_count + 1}/{max_retries}..."
                )
                await asyncio.sleep(retry_delay)
            else:
                logger.error(
                    f"All search engines failed after {max_retries} retries. Giving up."
                )

        # Try YouTube fallback
        logger.info("⚠️ All HTTP engines failed. Attempting YouTube search fallback...")
        try:
            youtube_results = await self._perform_youtube_fallback(query, num_results)
            if youtube_results:
                return SearchResponse(
                    query=query,
                    results=youtube_results,
                    metadata=SearchMetadata(
                        total_results=len(youtube_results),
                        language=lang,
                        country=country,
                    ),
                )
        except Exception as e:
            logger.error(f"YouTube fallback failed: {e}")

        # Return an error response
        return SearchResponse(
            query=query,
            error=f"All search engines (including YouTube fallback) failed after {max_retries + 1} attempts",
        )

    async def _try_all_engines(
        self, query: str, num_results: int, search_params: Dict[str, Any]
    ) -> List[SearchResult]:
        """Try all search engines in the configured order."""
        engine_order = self._get_engine_order()
        failed_engines = []

        for engine_name in engine_order:
            engine = self._search_engine[engine_name]
            logger.info(f"🔎 Attempting search with {engine_name.capitalize()}...")
            search_items = await self._perform_search_with_engine(
                engine, query, num_results, search_params
            )

            if not search_items:
                continue

            if failed_engines:
                logger.info(
                    f"Search successful with {engine_name.capitalize()} after trying: {', '.join(failed_engines)}"
                )

            # Transform search items into structured results
            return [
                SearchResult(
                    position=i + 1,
                    url=item.url,
                    title=item.title
                    or f"Result {i+1}",  # Ensure we always have a title
                    description=item.description or "",
                    source=engine_name,
                )
                for i, item in enumerate(search_items)
            ]

        if failed_engines:
            logger.error(f"All search engines failed: {', '.join(failed_engines)}")
        return []

    async def _fetch_content_for_results(
        self, results: List[SearchResult]
    ) -> List[SearchResult]:
        """Fetch and add web content to search results."""
        if not results:
            return []

        # Create tasks for each result
        tasks = [self._fetch_single_result_content(result) for result in results]

        # Type annotation to help type checker
        fetched_results = await asyncio.gather(*tasks)

        # Explicit validation of return type
        return [
            (
                result
                if isinstance(result, SearchResult)
                else SearchResult(**result.dict())
            )
            for result in fetched_results
        ]

    async def _fetch_single_result_content(self, result: SearchResult) -> SearchResult:
        """Fetch content for a single search result."""
        if result.url:
            content = await self.content_fetcher.fetch_content(result.url)
            if content:
                result.raw_content = content
        return result

    def _get_engine_order(self) -> List[str]:
        """Determines the order in which to try search engines."""
        preferred = (
            getattr(config.search_config, "engine", "google").lower()
            if config.search_config
            else "google"
        )
        fallbacks = (
            [engine.lower() for engine in config.search_config.fallback_engines]
            if config.search_config
            and hasattr(config.search_config, "fallback_engines")
            else []
        )

        # Start with preferred engine, then fallbacks, then remaining engines
        engine_order = [preferred] if preferred in self._search_engine else []
        engine_order.extend(
            [
                fb
                for fb in fallbacks
                if fb in self._search_engine and fb not in engine_order
            ]
        )
        engine_order.extend([e for e in self._search_engine if e not in engine_order])

        return engine_order

    @retry(
        stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    async def _perform_search_with_engine(
        self,
        engine: WebSearchEngine,
        query: str,
        num_results: int,
        search_params: Dict[str, Any],
    ) -> List[SearchItem]:
        """Execute search with the given engine and parameters."""
        return await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: list(
                engine.perform_search(
                    query,
                    num_results=num_results,
                    lang=search_params.get("lang"),
                    country=search_params.get("country"),
                )
            ),
        )

    async def _perform_youtube_fallback(self, query: str, num_results: int) -> List[SearchResult]:
        """Fallback to YouTube search and transcript extraction."""
        from app.youtube_search_helper import search_youtube
        from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound
        
        # 1. Search YouTube (visually/API)
        yt_result = await search_youtube(query, max_results=num_results)
        
        if not yt_result.success or not yt_result.results:
            return []
            
        results = []
        for item in yt_result.results:
            video_id = item.get("video_id")
            if not video_id:
                continue
                
            # 2. Fetch Transcript
            transcript_text = ""
            try:
                # Run synchronous API in executor
                transcript_list = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: YouTubeTranscriptApi.list_transcripts(video_id)
                )
                
                # Try to find English or auto-generated
                transcript = None
                try:
                    transcript = transcript_list.find_transcript(['en'])
                except:
                    try:
                        transcript = transcript_list.find_generated_transcript(['en'])
                    except:
                        # Take any available
                        for t in transcript_list:
                            transcript = t
                            break
                
                if transcript:
                    data = await asyncio.get_event_loop().run_in_executor(
                        None, lambda: transcript.fetch()
                    )
                    # Format: "text"
                    transcript_text = " ".join([d['text'] for d in data])
                
            except (TranscriptsDisabled, NoTranscriptFound):
                transcript_text = "No transcript available."
            except Exception as e:
                logger.warning(f"Failed to get transcript for {video_id}: {e}")
                transcript_text = "Transcript fetch failed."
            
            # 3. Create SearchResult
            results.append(SearchResult(
                position=len(results) + 1,
                title=f"[YouTube] {item.get('title')}",
                url=item.get('url'),
                description=item.get('description') or "",
                raw_content=transcript_text,
                source="youtube_transcript"
            ))
            
        return results
if __name__ == "__main__":
    web_search = WebSearch()
    search_response = asyncio.run(
        web_search.execute(
            query="Python programming", fetch_content=True, num_results=1
        )
    )
    print(search_response.to_tool_result())
