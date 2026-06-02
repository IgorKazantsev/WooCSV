from .base import BaseParser
import re

class GenericParser(BaseParser):
    """Universal parser for any e-commerce site"""
    
    def get_title(self):
        selectors = [
            'h1',
            '.product-title',
            '.product-name',
            '[itemprop="name"]',
            '.product__title',
            '.product_info_title',
            '.product-single__title',
            '.productView-title',
            '.product-details-title',
            '.product__info h1',
            '.product--title',
            '.product-name h1',
            '.title.product',
            '.product_page_title',
            '.product-main h1',
            '.product-header h1',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element and element.get_text(strip=True):
                return element.get_text(strip=True)[:200]
        
        meta_title = self.soup.find('meta', property='og:title')
        if meta_title and meta_title.get('content'):
            return meta_title.get('content')
        
        return None
    
    def get_price(self):
        selectors = [
            '.price',
            '.product-price',
            '.current-price',
            '[itemprop="price"]',
            '.price-new',
            '.special-price',
            '.product-single__price',
            '.product__price',
            '.productView-price',
            '.product-details-price',
            '.price-wrapper .price',
            '.product-info-price .price',
            '.product--price',
            '.woocommerce-Price-amount',
            '.price .amount',
            'p.price',
            '.product-price .amount',
            '.price__current',
            '.price-box .price',
            '.product-info-price',
            # NEW: WooCommerce specific
            '.woocommerce-Price-amount',
            '.woocommerce-price',
            '.product-price .woocommerce-Price-amount',
            '.price ins .woocommerce-Price-amount',
            '.price del .woocommerce-Price-amount',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                match = re.search(r'[\d\.,]+\s*[€$£]|[€$£]\s*[\d\.,]+', text)
                if match:
                    return match.group()
        
        text = self.soup.get_text()
        match = re.search(r'[€$£]\s*(\d+[\.,]\d{2})', text)
        if match:
            return match.group()
        
        return None
    
    def get_description(self):
        selectors = [
            '.description',
            '.product-description',
            '[itemprop="description"]',
            '.short-description',
            '.product__description',
            '.product-details-description',
            '.productView-description',
            '.product-info-description',
            '.product--description',
            '#description',
            '.tab-content',
            '.woocommerce-product-details__short-description',
            '.product-short-description',
            '.product-long-description',
            '.woocommerce-tabs .tab-content',
            '#tab-description',
            '.product-single__description',
            '.product-content',
            '.product-tab-content',
            '.product__details',
            '.product-info__description',
            '.product__description-long',
             # NEW: WordPress specific
            '.entry-content',
            '.post-content',
            '.product-content',
            '.product-details',
            '.product-description-wrap',
            '.product__description-wrap',
            '.product-info__description',
            '.product-main__description',
            # NEW: Content selectors
            '.content',
            '.main-content',
            '.post-content',
            '.entry-summary',
            '.product-summary',
            '.product-info',
            '.product-details',
            '.product-description',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                if len(text) > 50:
                    return text[:3000]
        
        # Find any div with description-related class
        for div in self.soup.find_all('div', class_=re.compile(r'(desc|description|content|details|summary)', re.I)):
            text = div.get_text(strip=True)
            if len(text) > 100:
                return text[:3000]
        
        # Meta fallback
        meta_desc = self.soup.find('meta', {'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            return meta_desc.get('content')
        
        og_desc = self.soup.find('meta', property='og:description')
        if og_desc and og_desc.get('content'):
            return og_desc.get('content')
        
        return None
    
    def get_sku(self):
        selectors = [
            '.sku',
            '.product-sku',
            '[itemprop="sku"]',
            '.article',
            '.product__sku',
            '.product-details-sku',
            '.productView-sku',
            '.product-info-sku',
            '.sku_wrapper',
            '.product_meta .sku',
            '.product-view__sku',
            '.product-sku .value',
            '.product-code',
            '.product-id',
            '.reference',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                match = re.search(r'[A-Z0-9]{4,}', text)
                if match:
                    return match.group()
        return None
    
    def get_images(self):
        images = []
        
        og_image = self.soup.find('meta', property='og:image')
        if og_image and og_image.get('content'):
            images.append(og_image.get('content'))
        
        selectors = [
            '.product-image img',
            '.gallery img',
            '[itemprop="image"]',
            '.product__gallery img',
            '.product-view__gallery img',
            '.product-image-gallery img',
            '.product-details-image img',
            '.woocommerce-product-gallery img',
            '.product-gallery__image img',
            '.product-single__thumbnail img',
            '.gallery-placeholder img',
            '.fotorama__img',
        ]
        
        for selector in selectors:
            for img in self.soup.select(selector):
                src = img.get('src') or img.get('data-src') or img.get('data-large')
                if src and src not in images and not src.startswith('data:'):
                    images.append(src)
        
        return images[:5]
    
    def get_categories(self):
        categories = []
        selectors = [
            '.product-categories a',
            '.posted_in a',
            '.product-meta .category',
            '.product-category',
            '.breadcrumb a',
            '.breadcrumbs a',
            '.product-breadcrumb a',
            '.woocommerce-breadcrumb a',
            '.cat-links a',
        ]
        
        for selector in selectors:
            for element in self.soup.select(selector):
                text = element.get_text(strip=True)
                if text and text not in categories and 'home' not in text.lower() and 'shop' not in text.lower():
                    categories.append(text)
        
        return categories[:3]
    
    def get_brand(self):
        selectors = [
            '.brand',
            '.product-brand',
            '[itemprop="brand"]',
            '.manufacturer',
            '.product-manufacturer',
            '.product-meta .brand',
            '.product-brand-name',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return None
    
    def get_weight(self):
        selectors = [
            '.weight',
            '.product-weight',
            '[itemprop="weight"]',
            '.product-details-weight',
            '.product__weight',
            '.product-weight-value',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                match = re.search(r'[\d\.,]+\s*(kg|g|lbs|g)', text.lower())
                if match:
                    return match.group()
        return None
    
    def get_dimensions(self):
        selectors = [
            '.dimensions',
            '.product-dimensions',
            '[itemprop="dimensions"]',
            '.product-details-dimensions',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return None
    
    def extract(self):
        """Extract all product data"""
        return {
            'title': self.get_title(),
            'price': self.get_price(),
            'description': self.get_description(),
            'sku': self.get_sku(),
            'images': self.get_images(),
            'categories': self.get_categories(),
            'brand': self.get_brand(),
            'weight': self.get_weight(),
            'dimensions': self.get_dimensions(),
            'url': self.url
        }