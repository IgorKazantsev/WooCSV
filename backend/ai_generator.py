import os
import json
from openai import OpenAI
from typing import Dict, Any, List

class AIGenerator:
    def __init__(self):
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            print("Warning: OPENAI_API_KEY not set")
        self.client = OpenAI(api_key=api_key) if api_key else None
    
    def generate_product_content(self, product_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate content for ALL fields based on custom prompts.
        
        Expected product_data:
        {
            'name': str,
            'sku': str,
            'regular_price': str,
            'description': str,
            'language': str,
            'keywords': str,
            'all_fields': List[str],
            'custom_prompts': Dict[str, str]
        }
        """
        
        if not self.client:
            return {}
        
        # Build field instructions from user's prompts
        fields_instructions = []
        for field_name in product_data.get('all_fields', []):
            prompt_text = product_data.get('custom_prompts', {}).get(field_name, f'Generate {field_name}')
            fields_instructions.append(f'"{field_name}": {prompt_text}')
        
        fields_section = ",\n    ".join(fields_instructions)
        
        prompt = f"""
You are a professional e-commerce copywriter and SEO expert.

PRODUCT INFORMATION:
- Name: {product_data.get('name', '')}
- SKU: {product_data.get('sku', '')}
- Regular Price: {product_data.get('regular_price', '')}
- Raw Description: {product_data.get('description', '')[:1500]}
- Keywords: {product_data.get('keywords', '')}
- Language: {product_data.get('language', 'en')}

TASK:
Generate values for the following fields according to their specific instructions.
Write as a native {product_data.get('language', 'en')} speaker.
Use the original product data above as context (name, price, description, keywords).
Return ONLY valid JSON, no other text.

FIELDS TO GENERATE:
{{
    {fields_section}
}}

JSON FORMAT (example):
{{
    "Name": "Premium Product Name",
    "Description": "Full description with benefits...",
    "Short description": "Short punchy text",
    "Categories": "Category1 > Subcategory, Category2"
}}

Return ONLY JSON, nothing else.
"""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an SEO expert for e-commerce. Return only valid JSON. Use the exact field names as specified."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            
            # Ensure all requested fields are present
            for field_name in product_data.get('all_fields', []):
                if field_name not in result:
                    result[field_name] = ''
            
            return result
            
        except Exception as e:
            print(f"AI generation error: {e}")
            return {}