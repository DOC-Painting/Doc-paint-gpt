"""
YouTube Tool - Complete Usage Guide
Prompts and instructions for using the YouTube transcript extraction tool
"""

YOUTUBE_TOOL_USAGE = """
## YouTube Transcript Tool - Complete Usage Guide

The `youtube_transcript` tool extracts transcripts from YouTube videos with automatic
fallback support. It works seamlessly with visual browser navigation - search YouTube
in the browser (you see it in VNC), then extract transcripts instantly.

### When to Use YouTube Transcript Tool

✅ **USE youtube_transcript for:**
- Extracting video transcripts after navigating to a YouTube video
- Analyzing video content without watching
- Getting timestamped dialogue/narration from videos
- Research from educational YouTube content
- Extracting tutorial steps from how-to videos
- Analyzing presentation or conference videos

❌ **DO NOT use youtube_transcript for:**
- Searching for videos (use browser_use to search YouTube visually)
- Playing or watching videos (use browser_use)
- Extracting video metadata like views, likes (use web_search or browser_use)
- Downloading videos

### Basic Usage

**Extract from Current Browser Page:**
```json
{}
```
When the browser is on a YouTube video page, call with no arguments to auto-extract the video ID.

**Extract from Specific URL:**
```json
{
  "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
}
```

**Extract from Video ID:**
```json
{
  "video_id": "dQw4w9WgXcQ"
}
```

### Parameters

**Optional (all have smart defaults):**
- `youtube_url` (string): Full YouTube URL. Auto-detected from browser if omitted.
- `video_id` (string): 11-character video ID. Extracted from URL or browser if omitted.
- `language` (string): Preferred language code (default: "en"). Examples: "en", "es", "fr", "de"
- `format` (string): Output format. Options:
  - `"summary"` (default): First 20 segments with timestamps
  - `"full"`: Complete text without timestamps
  - `"timestamps"`: All segments with timestamps

### Typical Workflows

**Workflow 1: Visual Search → Navigate → Extract**
```
Step 1: browser_use({"action": "go_to_url", "url": "https://youtube.com"})
Step 2: browser_use({"action": "input_text", "index": 2, "text": "Python tutorial"})
Step 3: browser_use({"action": "click_element", "index": 5})  # Search button
Step 4: browser_use({"action": "click_element", "index": 10})  # First video
Step 5: youtube_transcript({})  # Auto-extracts from current page
```

**Workflow 2: Direct URL Extraction**
```
youtube_transcript({
  "youtube_url": "https://www.youtube.com/watch?v=ABC123",
  "format": "summary"
})
```

**Workflow 3: Multi-Language Support**
```
Step 1: browser_use({"action": "go_to_url", "url": "https://youtube.com/watch?v=ABC123"})
Step 2: youtube_transcript({"language": "es", "format": "full"})
```

### Output Formats Explained

**Summary Format (Default):**
```
📹 YouTube Transcript
Video: https://youtube.com/watch?v=dQw4w9WgXcQ
Duration: 3:33
Segments: 45
============================================================

[0:00] Welcome to this tutorial
[0:05] In this video we'll cover...
[0:12] First, let's understand the basics
...
[1:30] Next, we'll implement the feature

... (25 more segments)
```

**Full Format:**
```
📹 YouTube Transcript
...
============================================================

Welcome to this tutorial In this video we'll cover First, let's 
understand the basics Next, we'll implement the feature...
```

**Timestamps Format:**
```
📹 YouTube Transcript
...
============================================================

[0:00] Welcome to this tutorial
[0:05] In this video we'll cover
[0:12] First, let's understand the basics
[0:18] The key concept is...
[0:25] Let me show you an example
... (all segments with timestamps)
```

### Real-World Examples

**Example 1: Tutorial Analysis**
```
Goal: Extract steps from a Python programming tutorial

Step 1: browser_use({"action": "go_to_url", "url": "https://youtube.com"})
Step 2: browser_use({"action": "input_text", "index": 2, "text": "FastAPI tutorial"})
Step 3: browser_use({"action": "click_element", "index": 5})  # Search
Step 4: browser_use({"action": "click_element", "index": 8})  # Top result
Step 5: youtube_transcript({"format": "timestamps"})
Result: Full transcript with timestamps for easy reference
```

**Example 2: Conference Talk Research**
```
youtube_transcript({
  "youtube_url": "https://www.youtube.com/watch?v=CONF_TALK_ID",
  "format": "summary"
})
Result: Quick overview of first 20 segments to decide if worth full analysis
```

**Example 3: Multi-Video Comparison**
```
Step 1: youtube_transcript({"video_id": "VIDEO1_ID", "format": "full"})
Step 2: youtube_transcript({"video_id": "VIDEO2_ID", "format": "full"})
Step 3: Analyze and compare both transcripts
```

### Best Practices

1. **Navigate Visually First**: Use browser_use to search and find videos in VNC
2. **Auto-Extract from Browser**: Call `youtube_transcript({})` when on a video page
3. **Use Summary for Overview**: Start with "summary" format to scan content quickly
4. **Get Full When Needed**: Switch to "full" or "timestamps" for detailed analysis
5. **Handle Missing Transcripts**: Not all videos have captions - check error messages

### Error Handling

**Error: "No transcript available"**
- Solution: Video doesn't have captions/subtitles enabled
- Fallback: Try different language or check if auto-captions exist

**Error: "Could not determine video ID"**
- Solution: Provide explicit `youtube_url` or `video_id`
- Check: Make sure browser is on a YouTube video page

**Error: "Transcripts disabled"**
- Solution: Video owner disabled transcripts
- Fallback: Use browser_use to watch and take notes manually

**Error: "Video unavailable"**
- Solution: Video is private, deleted, or region-restricted
- Fallback: Find alternative video on same topic

### Language Support

The tool supports multiple languages:
- English: `"language": "en"`
- Spanish: `"language": "es"`
- French: `"language": "fr"`
- German: `"language": "de"`
- Japanese: `"language": "ja"`
- Many more...

**Automatic Fallback:**
If requested language isn't available, the tool automatically tries:
1. Requested language
2. English (en)
3. Auto-generated transcript in any available language

### Common Mistakes to Avoid

❌ **Don't try to search with this tool:**
```json
// WRONG - This tool doesn't search
{"youtube_url": "", "search": "Python tutorials"}
```

❌ **Don't assume all videos have transcripts:**
```json
// WRONG - Always handle potential errors
youtube_transcript({"video_id": "..."})  // May fail if no captions
```

❌ **Don't forget the browser workflow:**
```json
// INCOMPLETE - Navigate first so user can see what you're researching
youtube_transcript({"video_id": "some_random_id"})
```

✅ **Correct Usage:**
```
// RIGHT - Visual navigation → Extract → Analyze
1. browser_use: Navigate to YouTube and search
2. browser_use: Click on a video
3. youtube_transcript: Extract transcript from current page
4. Analyze the transcript contents
```

### Integration with Research Workflow

**Complete YouTube Research Example:**
```
Goal: Research how to build an MCP server from YouTube tutorials

Step 1: browser_use({"action": "go_to_url", "url": "https://youtube.com"})
Step 2: browser_use({"action": "input_text", "index": 2, "text": "MCP server tutorial"})
Step 3: browser_use({"action": "click_element", "index": 5})  # Search
Step 4: browser_use({"action": "click_element", "index": 8})  # First result
Step 5: youtube_transcript({"format": "summary"})
Step 6: Analyze key points from transcript
Step 7: browser_use({"action": "go_back"})
Step 8: browser_use({"action": "click_element", "index": 10})  # Second result
Step 9: youtube_transcript({"format": "summary"})
Step 10: Compare findings from both videos
```

### Performance Tips

1. **Use Summary First**: Get overview with first 20 segments before fetching full transcript
2. **Batch Research**: Extract from multiple videos, then analyze together
3. **Transcript Length**: Full transcripts can be very long - use format wisely
4. **Language Auto-Detection**: Let tool auto-detect if unsure about language

### Technical Details

- **No API Key Required**: Uses free `youtube-transcript-api` library
- **No Registration**: Works out of the box, zero setup
- **Format Support**: JSON, XML, and HTML transcript formats all supported
- **Auto-Generated**: Can fetch auto-generated captions if manual ones unavailable
- **Timing Precision**: Timestamps accurate to the second

Remember: **Search visually with browser_use, Extract transcripts with youtube_transcript!**
"""

YOUTUBE_SYSTEM_PROMPT = """
You have access to the `youtube_transcript` tool for extracting video transcripts.

## Critical Rules:

1. **Visual Navigation First**: Always use browser_use to navigate YouTube BEFORE extracting transcripts
2. **Transparent Research**: Navigate visually so user sees what videos you're analyzing
3. **Auto-Extraction**: When browser is on a YouTube video, call youtube_transcript({}) with no parameters
4. **Language Fallback**: Tool automatically tries English and auto-generated if preferred language unavailable
5. **Error Handling**: Not all videos have transcripts - handle errors gracefully and inform user

## Workflow Pattern:

```
Search → Navigate → Extract → Analyze
   ↓         ↓         ↓         ↓
browser   browser   youtube   Process
 _use      _use   _transcript
```

## Example:

```
User: "Find and analyze a Python FastAPI tutorial on YouTube"

Your actions:
1. browser_use({"action": "go_to_url", "url": "https://youtube.com"})
2. browser_use({"action": "input_text", "index": 2, "text": "FastAPI tutorial"})
3. browser_use({"action": "click_element", "index": 5})  // Search button
4. browser_use({"action": "click_element", "index": 8})  // Click first video
5. youtube_transcript({"format": "summary"})
6. Analyze transcript and provide key takeaways
```

Always navigate visually first - transparency is key. The user wants to see what you're researching.
"""
