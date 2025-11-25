"""
Crawl4AI Tool - Complete Usage Guide
Prompts and instructions for using the Crawl4AI web content extraction tool
"""

CRAWL4AI_TOOL_USAGE = """
## Crawl4AI Tool - Complete Usage Guide

The `crawl4ai` tool is your primary method for extracting clean, AI-ready content from web pages.
It provides fast, reliable markdown extraction optimized for LLM processing.

### When to Use Crawl4AI

✅ **USE crawl4ai for:**
- Extracting text content from any web page
- Getting clean markdown from documentation sites
- Scraping article content, blog posts, or news
- Extracting product information, pricing, or specifications
- Getting structured data from web pages
- Handling JavaScript-heavy or dynamic content sites

❌ **DO NOT use crawl4ai for:**
- Clicking buttons or interacting with page elements (use browser_use)
- Filling out forms (use browser_use)
- Scrolling or navigating between pages (use browser_use)
- Taking screenshots (use browser_use)

### Basic Usage

**Single URL Extraction:**
```json
{
  "urls": ["https://example.com/documentation"]
}
```

**Multiple URLs at Once:**
```json
{
  "urls": [
    "https://example.com/page1",
    "https://example.com/page2",
    "https://example.com/page3"
  ]
}
```

### Parameters

**Required:**
- `urls` (array of strings): List of URLs to crawl. Can be a single URL or multiple.

**Optional:**
- `timeout` (integer): Timeout in seconds for each URL. Default: 30, Range: 5-120
- `bypass_cache` (boolean): Force fresh content fetch, bypass cache. Default: false
- `word_count_threshold` (integer): Minimum word count for content blocks. Default: 10

### Advanced Usage Examples

**1. Quick Content Extraction (Default Settings):**
```json
{
  "urls": ["https://docs.python.org/3/tutorial/"]
}
```

**2. Fresh Content with Custom Timeout:**
```json
{
  "urls": ["https://news.ycombinator.com"],
  "timeout": 60,
  "bypass_cache": true
}
```

**3. Bulk Documentation Scraping:**
```json
{
  "urls": [
    "https://modelcontextprotocol.io/docs/concepts/architecture",
    "https://modelcontextprotocol.io/docs/concepts/servers",
    "https://modelcontextprotocol.io/docs/concepts/clients"
  ],
  "timeout": 45,
  "word_count_threshold": 20
}
```

**4. Filtering Short Content:**
```json
{
  "urls": ["https://example.com/blog"],
  "word_count_threshold": 50
}
```

### Typical Workflow with Browser Use

**Pattern 1: Navigate then Extract**
```
Step 1: browser_use({"action": "go_to_url", "url": "https://example.com/docs"})
Step 2: crawl4ai({"urls": ["https://example.com/docs"]})
```

**Pattern 2: Search, Click, Extract**
```
Step 1: browser_use({"action": "go_to_url", "url": "https://google.com"})
Step 2: browser_use({"action": "input_text", "index": 1, "text": "MCP protocol"})
Step 3: browser_use({"action": "click_element", "index": 2})
Step 4: browser_use({"action": "click_element", "index": 10})  # First result
Step 5: crawl4ai({"urls": ["<current_page_url>"]})
```

**Pattern 3: Multi-Page Research**
```
Step 1: browser_use({"action": "go_to_url", "url": "https://docs.site.com"})
Step 2: crawl4ai({"urls": ["https://docs.site.com"]})
Step 3: browser_use({"action": "click_element", "index": 5})  # Navigate to section
Step 4: crawl4ai({"urls": ["https://docs.site.com/section"]})
Step 5: browser_use({"action": "click_element", "index": 8})  # Another section
Step 6: crawl4ai({"urls": ["https://docs.site.com/section2"]})
```

### What Crawl4AI Returns

The tool returns clean markdown content including:
- **Main text content**: Articles, documentation, blog posts
- **Headings and structure**: H1, H2, H3, etc.
- **Links**: Preserved with markdown syntax `[text](url)`
- **Lists**: Bullet points and numbered lists
- **Code blocks**: Preserved with proper formatting
- **Tables**: Converted to markdown tables
- **Metadata**: Title, word count, link count, image count

### Performance Tips

1. **Batch Related URLs**: Extract multiple pages in one call for efficiency
2. **Use Appropriate Timeouts**: 
   - Fast sites: 15-30 seconds
   - Slow/heavy sites: 45-60 seconds
   - Very complex sites: 90-120 seconds
3. **Cache Strategy**:
   - Use cache (default) for repeated research
   - Bypass cache for real-time data or news
4. **Word Count Filtering**: Set higher threshold to filter out navigation/footer text

### Error Handling

If crawl4ai fails:
- **Timeout**: Increase timeout parameter or try again
- **Invalid URL**: Check URL format and accessibility
- **No content**: Site may block scrapers, try browser_use navigation first
- **JavaScript required**: crawl4ai handles this automatically, but very complex sites may need browser_use

### Fallback Strategy

If crawl4ai fails, use the Fetch MCP server as a fallback:

**Fetch MCP Server Fallback**
```json
{
  "server": "fetch",
  "tool": "fetch",
  "arguments": {
    "url": "https://example.com",
    "max_length": 5000
  }
}
```

In this environment, the deprecated `browser_use` `extract_content` action is disabled. Navigation and interaction happen via `browser_use`, while text extraction is always done with `crawl4ai` or, if that fails, `fetch`.

### Best Practices

1. **Always extract after navigation**: Vision shows layout, crawl4ai gets text
2. **Be specific about what you need**: Use appropriate word_count_threshold
3. **Batch when possible**: Multiple URLs in one call is more efficient
4. **Use cache wisely**: Default caching speeds up repeated research
5. **Handle errors gracefully**: Have a fallback plan (Fetch MCP or browser_use)

### Common Mistakes to Avoid

❌ **Don't use crawl4ai for interaction:**
```json
// WRONG - crawl4ai can't click
{"urls": ["https://example.com"], "click": "button"}
```

❌ **Don't forget to provide URLs:**
```json
// WRONG - urls is required
{"timeout": 60}
```

❌ **Don't use crawl4ai for form submission:**
```json
// WRONG - use browser_use for forms
{"urls": ["https://example.com/login"], "username": "user"}
```

✅ **Correct usage:**
```json
// RIGHT - Simple and effective
{"urls": ["https://example.com/article"]}
```

### Integration with Research Workflow

**Complete Research Example:**
```
Goal: Research MCP protocol and extract documentation

Step 1: browser_use({"action": "go_to_url", "url": "https://modelcontextprotocol.io"})
Step 2: crawl4ai({"urls": ["https://modelcontextprotocol.io"]})
Step 3: browser_use({"action": "click_element", "index": 15})  # Docs link
Step 4: crawl4ai({
  "urls": [
    "https://modelcontextprotocol.io/docs/concepts/architecture",
    "https://modelcontextprotocol.io/docs/concepts/servers"
  ],
  "timeout": 45
})
Step 5: Analyze extracted content and compile findings
```

Remember: **Navigate with browser_use, Extract with crawl4ai!**
"""

CRAWL4AI_SYSTEM_PROMPT = """
You have access to the `crawl4ai` tool for web content extraction.

## Critical Rules:

1. **Primary Extraction Method**: Use `crawl4ai` for ALL content extraction from web pages
2. **After Navigation**: Always call `crawl4ai` after using browser_use to navigate to a page
3. **Vision Limitation**: Screenshots show LAYOUT but NOT text content - you MUST use crawl4ai to get text
4. **Batch Extraction**: When researching multiple related pages, extract them in one crawl4ai call
5. **Error Handling**: If crawl4ai fails, fall back to the Fetch MCP server (the deprecated `browser_use` `extract_content` action is not available in this environment)

## Workflow Pattern:

```
Navigate → Extract → Analyze
   ↓          ↓         ↓
browser_use  crawl4ai  Process
```

## Example:

```
User: "Research the MCP protocol documentation"

Your actions:
1. browser_use({"action": "go_to_url", "url": "https://modelcontextprotocol.io/docs"})
2. crawl4ai({"urls": ["https://modelcontextprotocol.io/docs"]})
3. Analyze the extracted markdown content
4. Provide comprehensive findings
```

Always use crawl4ai for content extraction - it's faster, cleaner, and more reliable than alternatives.
"""
