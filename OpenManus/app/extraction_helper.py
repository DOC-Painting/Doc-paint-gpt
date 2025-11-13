"""
Targeted Extraction Helper - Extract specific information from DOM/markdown
Implements text-first navigation with minimal context growth
"""

import re
from typing import Dict, Any, Optional, List
from app.utils.logger import logger


class ExtractionHelper:
    """
    Extracts specific information from DOM/markdown content without dumping full page text.
    Uses small LLM passes to target exactly what the agent needs.
    """
    
    def __init__(self):
        self.extraction_patterns = {
            'ship_date': r'(ship|shipping|delivery|arrival).{0,30}(date|time|estimate|window)',
            'price': r'(\$|€|£|¥)\s*\d+[\d,]*\.?\d*',
            'availability': r'(in stock|out of stock|available|unavailable|pre.?order|backorder)',
            'rating': r'(\d+(\.\d+)?\s*/\s*5|\d+(\.\d+)?\s*stars?)',
            'specifications': r'(specs?|specifications|details|features):?\s*([^\n]+)',
            'contact': r'(contact|email|phone|support).{0,30}(info|@|\d{3})',
            'address': r'\d+\s+[A-Za-z\s]+,\s*[A-Za-z\s]+,\s*[A-Z]{2}\s+\d{5}',
            'dimensions': r'(\d+[\d,]*\.?\d*\s*(in|inch|inches|cm|centimeters?|mm|millimeters?|ft|feet|m|meters?))',
            'weight': r'(\d+[\d,]*\.?\d*\s*(lb|lbs|pounds?|oz|ounces?|kg|kilograms?|g|grams?))',
            'color': r'(color|colour):?\s*([A-Za-z]+)',
            'size': r'(size):?\s*([A-Za-z0-9]+)',
            'model': r'(model|sku|part.?number|mpn):?\s*([A-Z0-9-]+)',
            'warranty': r'(warranty|guarantee).{0,50}(year|month|day|lifetime|limited)',
            'return_policy': r'(return|refund|exchange).{0,50}(day|policy|terms)',
            'shipping_cost': r'(shipping|delivery).{0,20}(free|\$|€|£|¥)\s*\d*',
            'discount': r'(\d+%\s*off|save\s*\d+%|discount)',
            'reviews_count': r'(\d+[\d,]*\s*reviews?|\d+[\d,]*\s*ratings?)',
            'brand': r'(brand|manufacturer|by):?\s*([A-Za-z0-9]+)',
            'category': r'(category|department|section):?\s*([A-Za-z0-9]+)',
        }
    
    async def extract_specific_info(
        self, 
        content: str, 
        extraction_target: str,
        llm_helper: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Extract specific information from content using pattern matching + optional LLM refinement.
        
        Args:
            content: DOM/markdown content to search
            extraction_target: What to extract (e.g., 'ship_date', 'price', 'specifications')
            llm_helper: Optional LLM helper for refining ambiguous matches
            
        Returns:
            Dict with extracted value, confidence, and context
        """
        try:
            logger.info(f"🔍 Extracting '{extraction_target}' from content")
            
            # First try pattern matching for speed
            pattern = self.extraction_patterns.get(extraction_target.lower())
            if pattern:
                matches = re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE)
                matches_list = list(matches)
                
                if matches_list:
                    # Take the best match (usually first)
                    best_match = matches_list[0]
                    context_start = max(0, best_match.start() - 100)
                    context_end = min(len(content), best_match.end() + 100)
                    
                    result = {
                        "value": best_match.group(0),
                        "confidence": 0.8,
                        "context": content[context_start:context_end],
                        "method": "pattern_match",
                        "target": extraction_target
                    }
                    
                    logger.info(f"✅ Pattern match found: {result['value'][:50]}...")
                    return result
            
            # If no pattern match and LLM helper available, use targeted LLM query
            if llm_helper:
                logger.info("🤖 Falling back to targeted LLM extraction")
                
                # Create focused prompt for LLM
                prompt = f"""Extract the {extraction_target} from the following content. 
If found, provide the exact value and brief context.
If not found, respond with "NOT_FOUND".

Content excerpt:
{content[:2000]}  # Limit context to prevent token bloat

Target: {extraction_target}"""
                
                # Use small, fast model for extraction
                response = await llm_helper.ask([{"role": "user", "content": prompt}], stream=False)
                
                if "NOT_FOUND" not in response:
                    result = {
                        "value": response.strip(),
                        "confidence": 0.6,
                        "context": content[:200],
                        "method": "llm_extraction",
                        "target": extraction_target
                    }
                    logger.info(f"✅ LLM extraction found: {result['value'][:50]}...")
                    return result
            
            logger.info(f"❌ No extraction found for: {extraction_target}")
            return {
                "value": None,
                "confidence": 0.0,
                "context": None,
                "method": "none",
                "target": extraction_target
            }
            
        except Exception as e:
            logger.error(f"❌ Extraction error for '{extraction_target}': {e}")
            return {
                "value": None,
                "confidence": 0.0,
                "context": None,
                "method": "error",
                "target": extraction_target,
                "error": str(e)
            }
    
    async def extract_multiple(
        self, 
        content: str, 
        targets: List[str],
        llm_helper: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Extract multiple pieces of information in one pass.
        
        Args:
            content: DOM/markdown content
            targets: List of extraction targets
            llm_helper: Optional LLM helper
            
        Returns:
            Dict mapping targets to extraction results
        """
        results = {}
        
        for target in targets:
            result = await self.extract_specific_info(content, target, llm_helper)
            results[target] = result
        
        # Log summary
        found = sum(1 for r in results.values() if r["value"] is not None)
        logger.info(f"📊 Extraction complete: {found}/{len(targets)} targets found")
        
        return results
    
    def get_extraction_suggestions(self, user_query: str) -> List[str]:
        """
        Suggest extraction targets based on user query.
        
        Args:
            user_query: User's research or information need
            
        Returns:
            List of relevant extraction targets
        """
        query_lower = user_query.lower()
        suggestions = []
        
        # Map query patterns to extraction targets
        if any(word in query_lower for word in ['ship', 'delivery', 'arrive', 'when']):
            suggestions.append('ship_date')
        
        if any(word in query_lower for word in ['price', 'cost', 'how much', 'expensive', 'cheap']):
            suggestions.append('price')
        
        if any(word in query_lower for word in ['stock', 'available', 'in stock', 'out of stock']):
            suggestions.append('availability')
        
        if any(word in query_lower for word in ['rating', 'review', 'stars', 'quality']):
            suggestions.append('rating')
            suggestions.append('reviews_count')
        
        if any(word in query_lower for word in ['spec', 'feature', 'detail', 'what is', 'information']):
            suggestions.append('specifications')
        
        if any(word in query_lower for word in ['contact', 'email', 'phone', 'support']):
            suggestions.append('contact')
        
        if any(word in query_lower for word in ['size', 'dimension', 'measure', 'big', 'small']):
            suggestions.append('dimensions')
            suggestions.append('size')
        
        if any(word in query_lower for word in ['weight', 'heavy', 'light']):
            suggestions.append('weight')
        
        if any(word in query_lower for word in ['color', 'colour', 'what color']):
            suggestions.append('color')
        
        if any(word in query_lower for word in ['model', 'version', 'type', 'which']):
            suggestions.append('model')
        
        if any(word in query_lower for word in ['warranty', 'guarantee', 'cover', 'protect']):
            suggestions.append('warranty')
        
        if any(word in query_lower for word in ['return', 'refund', 'exchange', 'policy']):
            suggestions.append('return_policy')
        
        if any(word in query_lower for word in ['shipping cost', 'delivery fee', 'shipping fee']):
            suggestions.append('shipping_cost')
        
        if any(word in query_lower for word in ['discount', 'sale', 'off', 'save', 'deal']):
            suggestions.append('discount')
        
        if any(word in query_lower for word in ['brand', 'manufacturer', 'who makes', 'company']):
            suggestions.append('brand')
        
        if any(word in query_lower for word in ['category', 'type of', 'kind of', 'section']):
            suggestions.append('category')
        
        # Remove duplicates while preserving order
        seen = set()
        unique_suggestions = []
        for item in suggestions:
            if item not in seen:
                seen.add(item)
                unique_suggestions.append(item)
        
        return unique_suggestions


# Global extraction helper instance
_extraction_helper: Optional[ExtractionHelper] = None


def get_extraction_helper() -> ExtractionHelper:
    """Get or create the global extraction helper instance."""
    global _extraction_helper
    if _extraction_helper is None:
        _extraction_helper = ExtractionHelper()
    return _extraction_helper