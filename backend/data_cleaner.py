import re
from typing import Any, Optional

class DataCleaner:
    """Clean and normalize data from parsers"""
    
    @staticmethod
    def clean_price(price: Any) -> Optional[float]:
        """Convert price string to float"""
        if not price:
            return None
        
        price_str = str(price).strip()
        
        # Remove currency symbols and spaces
        price_str = re.sub(r'[€$£]', '', price_str)
        price_str = price_str.replace(' ', '')
        
        # Handle comma as decimal separator (e.g., "7,72" -> 7.72)
        if ',' in price_str and '.' in price_str:
            # "1,234.56" -> remove comma
            price_str = price_str.replace(',', '')
        elif ',' in price_str:
            # "7,72" -> replace comma with dot
            price_str = price_str.replace(',', '.')
        
        # Extract first number
        match = re.search(r'[\d\.]+', price_str)
        if match:
            return float(match.group())
        return None
    
    @staticmethod
    def clean_sku(sku: Any) -> Optional[str]:
        """Clean SKU"""
        if not sku:
            return None
        return str(sku).strip()[:100]
    
    @staticmethod
    def clean_name(name: Any) -> Optional[str]:
        """Clean product name"""
        if not name:
            return None
        return str(name).strip()[:500]
    
    @staticmethod
    def clean_text(text: Any, max_length: int = 5000) -> Optional[str]:
        """Clean long text (description)"""
        if not text:
            return None
        return str(text).strip()[:max_length]
    
    @staticmethod
    def clean_images(images: Any) -> str:
        """Convert images list to comma separated string"""
        if not images:
            return ''
        if isinstance(images, list):
            # Filter out empty, data: URLs, duplicates
            clean = []
            for img in images:
                if img and not img.startswith('data:'):
                    if img not in clean:
                        clean.append(img.strip())
            return ','.join(clean)
        return str(images)
    
    @staticmethod
    def clean_url(url: Any) -> Optional[str]:
        """Clean URL"""
        if not url:
            return None
        return str(url).strip()