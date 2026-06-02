from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime

@dataclass
class ProductData:
    """Intermediate product data before saving to DB"""
    
    # Raw data from parser
    raw: dict = field(default_factory=dict)
    
    # Basic info
    name: Optional[str] = None
    sku: Optional[str] = None
    regular_price: Optional[float] = None
    sale_price: Optional[float] = None
    description: Optional[str] = None
    short_description: Optional[str] = None
    source_url: Optional[str] = None
    bronze_path: Optional[str] = None
    
        # AI generated
    ai_name: Optional[str] = None    
    ai_description: Optional[str] = None
    ai_short_description: Optional[str] = None
    ai_categories: Optional[str] = None
    ai_tags: Optional[str] = None
    ai_meta_title: Optional[str] = None
    ai_meta_description: Optional[str] = None


    # Images
    images: List[str] = field(default_factory=list)
    
    # Categories & Tags
    categories: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    
    # Stock
    in_stock: bool = True
    stock_quantity: Optional[int] = None
    
    # Product type
    product_type: str = 'simple'
    published: bool = False
    featured: bool = False
    visibility: str = 'visible'
    allow_reviews: bool = True
    tax_status: str = 'taxable'
    backorders_allowed: str = 'no'
    
    # Processing
    status: str = 'pending'
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> dict:
        return {
            'name': self.name,  
            'sku': self.sku,
            'regular_price': self.regular_price,
            'sale_price': self.sale_price,
            'description': self.description,
            'short_description': self.short_description,
            'source_url': self.source_url,
            'images': self.images,
            'categories': self.categories,
            'tags': self.tags,
            'in_stock': 1 if self.in_stock else 0,
            'stock_quantity': self.stock_quantity,
            'product_type': self.product_type,
            'published': 1 if self.published else 0,
            'featured': 1 if self.featured else 0,
            'visibility': self.visibility,
            'allow_reviews': 1 if self.allow_reviews else 0,
            'tax_status': self.tax_status,
            'backorders_allowed': self.backorders_allowed,
            # AI fields
            'ai_name': self.ai_name,
            'ai_description': self.ai_description,
            'ai_short_description': self.ai_short_description,
            'ai_categories': self.ai_categories,
            'ai_tags': self.ai_tags,
            'ai_meta_title': self.ai_meta_title,
            'ai_meta_description': self.ai_meta_description,
        }
        
    def generate_ai(self, api_key=None):
        """Generate AI content"""
        from ai_generator import AIGenerator
        generator = AIGenerator()
        
        result = generator.generate_product_content({
            'name': self.name,           # ← убрал cleaned_
            'sku': self.sku,             # ← убрал cleaned_
            'regular_price': self.regular_price,  # ← убрал cleaned_
            'description': self.description,      # ← убрал cleaned_
        })
        self.ai_name = result.get('ai_name')
        self.ai_description = result.get('ai_description')
        self.ai_short_description = result.get('ai_short_description')
        self.ai_categories = result.get('ai_categories')
        self.ai_tags = result.get('ai_tags')
        self.ai_meta_title = result.get('ai_meta_title')
        self.ai_meta_description = result.get('ai_meta_description')
        
        self.status = 'ai_generated'
        return self