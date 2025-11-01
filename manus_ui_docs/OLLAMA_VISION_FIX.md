# Ollama Vision Model Fix for gemma3:27b-it-qat

## Problem
The `gemma3:27b-it-qat` multimodal model was not properly handling images because it wasn't recognized as a vision-capable model in OpenManus.

## Root Cause
In `/home/thedoc/metagpt/OpenManus/app/llm.py`, the `MULTIMODAL_MODELS` list only contained OpenAI and Anthropic models. Ollama vision models like `gemma3:27b-it-qat` were not included.

## Solution Applied

### 1. Added Ollama Vision Models to MULTIMODAL_MODELS List
```python
MULTIMODAL_MODELS = [
    "gpt-4-vision-preview",
    "gpt-4o",
    "gpt-4o-mini",
    "claude-3-opus-20240229",
    "claude-3-sonnet-20240307",
    "claude-3-haiku-20240307",
    # Ollama vision models
    "llama3.2-vision",
    "gemma3:27b-it-qat",
    "gemma3",  # Match any gemma3 variant
    "llava",  # LLaVA vision models
    "bakllava",  # BakLLaVA vision models
]
```

### 2. Improved Model Detection Logic
Enhanced the `supports_images` check to handle model variants:

```python
# Check if the model supports images (exact match or prefix match for variants)
supports_images = (
    self.model in MULTIMODAL_MODELS or
    any(self.model.startswith(m) for m in MULTIMODAL_MODELS if ':' not in m)
)
```

This allows:
- Exact matches: `gemma3:27b-it-qat` matches exactly
- Prefix matches: `gemma3:other-variant` matches `gemma3`
- Avoids false positives: Only checks models without `:` for prefix matching

## How It Works

When a message contains a `base64_image` field:

1. **Model Check**: System checks if model is in `MULTIMODAL_MODELS` or starts with a multimodal model name
2. **Image Formatting**: If supported, converts the base64 image to OpenAI's image_url format:
   ```python
   {
       "type": "image_url",
       "image_url": {
           "url": "data:image/jpeg;base64,{base64_image}"
       }
   }
   ```
3. **API Call**: Sends formatted message to Ollama with proper image data

## Configuration

Your current config in `/home/thedoc/metagpt/OpenManus/config/config.toml`:

```toml
[llm.vision]
api_type = 'ollama'
model = "gemma3:27b-it-qat"
base_url = "http://localhost:11434/v1"
api_key = "ollama"
max_tokens = 4096
temperature = 0.0
```

## Testing

To test vision capabilities:

```python
from app.schema import Message
from app.llm import LLM

llm = LLM()
messages = [
    Message.user_message(
        content="What's in this image?",
        base64_image="<your_base64_encoded_image>"
    )
]

response = await llm.aask(messages=messages)
print(response)
```

## Supported Ollama Vision Models

- `llama3.2-vision` - Llama 3.2 with vision
- `gemma3:27b-it-qat` - Gemma 3 27B quantized
- `gemma3` (any variant) - All Gemma 3 models
- `llava` - LLaVA vision models
- `bakllava` - BakLLaVA vision models

## Notes

- Ollama uses OpenAI-compatible API format for vision models
- Images must be base64-encoded JPEG/PNG
- The model will automatically receive images in the correct format
- No changes needed to your existing code - just ensure the model is configured correctly
