# 📸 Visual Grounding for Vision Models

## Overview

Visual grounding adds **numbered overlays** to screenshots, enabling vision models to see and reference specific UI elements. This solves the problem of "I can see the button, but how do I tell the system which one?"

---

## 🎯 What It Does

### **Before (Text Only)**
```
Model: "I need to click the submit button"
System: "There are 3 buttons on the page, which one?"
Model: "The blue one on the right"
System: "Still ambiguous..."
```

### **After (Visual Grounding)**
```
Model sees: Screenshot with green numbers on each element
Model: "Click element 5" ✅
System: Translates 5 → uid_abc123 → executes click
```

---

## 📊 How It Works

### **1. Screenshot + Element Detection**
```python
# JavaScript runs in browser to find all interactive elements
elements = [
  {
    "index": 1,
    "tag": "button",
    "text": "Login",
    "position": {"x": 100, "y": 200, "width": 80, "height": 40}
  },
  {
    "index": 2,
    "tag": "input",
    "type": "email",
    "position": {"x": 100, "y": 150, "width": 200, "height": 30}
  }
]
```

### **2. Annotation Layer**
```python
# PIL/Pillow draws on screenshot
for element in elements:
    # Draw green bounding box
    draw.rectangle(element.position, outline=(0, 255, 0), width=2)
    
    # Draw green label with white text
    draw.text((x, y), str(element.index), fill=(255, 255, 255))
```

### **3. Element Mapping**
```json
{
  "1": {
    "tag": "button",
    "text": "Login",
    "position": {"x": 100, "y": 200, ...}
  },
  "2": {
    "tag": "input",
    "type": "email",
    "placeholder": "Enter email",
    "position": {"x": 100, "y": 150, ...}
  }
}
```

---

## 🚀 API Endpoints

### **1. Annotated Screenshot Only**
```bash
GET /api/browser/annotated-screenshot?session_id=abc-123
```

**Response:**
```json
{
  "success": true,
  "annotated_image": "data:image/png;base64,iVBORw0KGgoAAAANS...",
  "element_map": {
    "1": {"tag": "button", "text": "Submit", ...},
    "2": {"tag": "input", "type": "text", ...},
    "3": {"tag": "a", "href": "/login", ...}
  },
  "element_count": 3,
  "instructions": "Reference elements by their green numbered labels"
}
```

### **2. Full Vision Context (Recommended)**
```bash
GET /api/browser/vision-context?session_id=abc-123
```

**Response:**
```json
{
  "timestamp": "2025-11-01T12:00:00",
  "has_visual": true,
  "has_semantic": true,
  "visual": {
    "annotated_image": "data:image/png;base64...",
    "element_map": {
      "1": {...},
      "2": {...}
    },
    "element_count": 45,
    "instructions": "Use numbered labels to reference elements"
  },
  "semantic": {
    "snapshot": "Full accessibility tree with UIDs and ARIA roles",
    "description": "Semantic structure for text-based understanding"
  },
  "usage_instructions": {
    "visual_mode": "Reference by number: 'Click element 5'",
    "semantic_mode": "Reference by UID: 'Click uid_abc123'",
    "hybrid_mode": "Cross-reference using element_map"
  }
}
```

---

## 🧠 Vision Model Integration

### **Prompt Template**
```python
prompt = f"""You are controlling a web browser. Here's what you see:

<image>
{annotated_screenshot}
</image>

Element Map:
{json.dumps(element_map, indent=2)}

Task: {user_goal}

Instructions:
- Reference elements by their GREEN NUMBER labels (e.g., "Click element 5")
- Element numbers are visible in the screenshot
- Use the element map to understand what each number represents

What action should I take next?"""
```

### **Model Response Example**
```json
{
  "thought": "I can see a login form with email input (element 2) and password input (element 3). The submit button is element 5.",
  "action": {
    "tool": "fill",
    "element": 2,
    "value": "user@example.com"
  },
  "next_action": "fill element 3 with password, then click element 5"
}
```

### **Translation Layer**
```python
# System translates element number to action
element_num = model_response["action"]["element"]  # 2
element_info = element_map[str(element_num)]

# Execute via browser proxy
await browser_execute({
    "tool": "fill",
    "parameters": {
        "uid": element_info["uid"],  # If available
        "value": "user@example.com"
    }
})

# OR use CDP directly with position
click_at_position(element_info["position"]["centerX"], 
                  element_info["position"]["centerY"])
```

---

## 🎨 Visual Styling

### **Default Styling**
```python
box_color = (0, 255, 0, 180)      # Green with transparency
text_color = (255, 255, 255, 255)  # White
text_bg_color = (0, 255, 0, 255)   # Solid green background
font_size = 14
```

### **Customization** (Future)
```python
annotator = VisualGroundingAnnotator()
annotator.box_color = (255, 0, 0, 180)  # Red boxes
annotator.font_size = 16  # Larger labels
```

---

## 🔄 Workflow Example

### **Full Session Flow**
```python
# 1. Model requests vision context
response = await get("/api/browser/vision-context?session_id=abc-123")

# 2. Model receives annotated image + element map
annotated_image = response["visual"]["annotated_image"]
element_map = response["visual"]["element_map"]
semantic_tree = response["semantic"]["snapshot"]

# 3. Model analyzes (vision model)
model_input = {
    "image": annotated_image,
    "context": f"Available elements: {element_map}",
    "task": "Login to the website"
}

model_output = vision_model.analyze(model_input)
# → "I see element 2 is the email input. Fill it with user@example.com"

# 4. Translate to action
action = {
    "session_id": "abc-123",
    "tool": "fill",
    "parameters": {
        "element_number": 2,  # From visual grounding
        "value": "user@example.com"
    }
}

# 5. Execute via browser proxy
result = await post("/api/browser/execute", action)

# 6. Get updated vision context
updated_context = await get("/api/browser/vision-context?session_id=abc-123")
# → New screenshot shows email filled, ready for next step
```

---

## 💡 Best Practices

### **When to Use Visual Grounding**

✅ **Good Use Cases:**
- Complex visual layouts (grids, carousels)
- When element text is ambiguous ("Submit" appears multiple times)
- Dynamic UIs where DOM changes frequently
- Elements without clear semantic identifiers

❌ **When Text Mode is Better:**
- Simple forms with unique labels
- When element UIDs are stable
- When vision model is unavailable
- Token budget is constrained (images are expensive)

### **Hybrid Approach (Recommended)**

```python
# Start with text-based snapshot
snapshot = await get_snapshot()

# If ambiguous, request visual grounding
if ambiguous_situation:
    visual_context = await get_vision_context()
    # Use numbers for precision
    
# Otherwise, continue with text/UIDs
else:
    # Use semantic understanding
```

---

## 🔧 Technical Details

### **Element Detection Logic**
```javascript
// Finds all interactive elements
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

// Filters to visible only
const isVisible = rect.width > 0 && 
                 rect.height > 0 && 
                 style.visibility !== 'hidden' &&
                 style.display !== 'none' &&
                 rect.top < window.innerHeight &&
                 rect.left < window.innerWidth;
```

### **Numbering Strategy**
- Sequential (1, 2, 3...) in DOM order
- Skips hidden/zero-size elements
- Skips elements outside viewport
- Numbers persist until page changes

### **Position Calculation**
```javascript
position: {
    x: rect.x,                    // Left edge
    y: rect.y,                    // Top edge
    width: rect.width,
    height: rect.height,
    centerX: rect.x + rect.width / 2,   // Click target
    centerY: rect.y + rect.height / 2   // Click target
}
```

---

## 📦 Dependencies

```bash
pip install Pillow  # For image annotation
```

**Fonts Required:**
- Default: DejaVu Sans Bold (Linux)
- Fallback: Arial (Windows)
- Last resort: PIL default font

---

## 🎯 Integration with Sequential Thinking

```python
# Thought 1: Get visual context
thought_1 = "I need to see what's on the page"
action_1 = await get_vision_context(session_id)

# Thought 2: Analyze visual
thought_2 = f"I see {element_count} interactive elements. Element 5 is the login button."
needs_more = True

# Thought 3: Take action
thought_3 = "I'll click element 5 to submit the form"
action_3 = await browser_execute({
    "tool": "click_element_by_number",
    "element_number": 5
})

# Thought 4: Verify
thought_4 = "Page navigated to dashboard. Login successful!"
needs_more = False
```

---

## 🚨 Error Handling

### **Common Issues**

**1. Pillow Not Installed**
```python
Error: "PIL/Pillow not installed. Run: pip install Pillow"
Solution: pip install Pillow
```

**2. No Interactive Elements Found**
```python
Response: {
    "annotated_image": "original_screenshot",
    "element_map": {},
    "message": "No interactive elements found"
}
```

**3. Font Loading Failed**
```python
# Falls back to default font
Warning: "Could not load TrueType font, using default"
```

---

## 📊 Performance

### **Token Cost Comparison**

**Text Only:**
```
Snapshot: ~2,000 tokens
Total: 2,000 tokens
```

**Visual Only:**
```
Image (1280x720): ~1,500 tokens (via vision API)
Element map: ~500 tokens
Total: 2,000 tokens
```

**Hybrid (Recommended):**
```
First call: Image + snapshot = 3,500 tokens
Subsequent: Text diffs only = 500 tokens
Smart!
```

---

## 🎓 Example Use Cases

### **1. Login Form**
```
Element 1: Email input
Element 2: Password input
Element 3: "Remember me" checkbox
Element 4: "Forgot password" link
Element 5: "Login" button

Action: Fill element 1, fill element 2, click element 5
```

### **2. Search Interface**
```
Element 1: Search input
Element 2: Search button
Element 3-12: Search result links
Element 13: "Next page" button

Action: Fill element 1 with "Python tutorial", click element 2
```

### **3. E-commerce Cart**
```
Element 1-5: Product quantity inputs
Element 6-10: "Remove" buttons for each product
Element 11: "Update cart" button
Element 12: "Proceed to checkout" button

Action: Change element 1 to "2", click element 11, click element 12
```

---

**Visual grounding = Vision models can now "point" at specific UI elements! 🎯**
