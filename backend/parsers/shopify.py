from .base import BaseParser

class ShopifyParser(BaseParser):
    """Parser for Shopify product pages"""
    
    def get_title(self):
        title = self.soup.find('h1', class_='product__title')
        if not title:
            title = self.soup.find('h1', itemprop='name')
        return title.get_text(strip=True) if title else None
    
    def get_price(self):
        price = self.soup.find('span', class_='price__current')
        if not price:
            price = self.soup.find('span', itemprop='price')
        return price.get_text(strip=True) if price else None
    
    def get_description(self):
        desc = self.soup.find('div', class_='product__description')
        if not desc:
            desc = self.soup.find('div', itemprop='description')
        return desc.get_text(strip=True) if desc else None
    
    def get_sku(self):
        sku = self.soup.find('span', class_='product__sku')
        return sku.get_text(strip=True) if sku else None
    
    def get_images(self):
        images = []
        gallery = self.soup.find('div', class_='product-gallery')
        if gallery:
            for img in gallery.find_all('img'):
                src = img.get('src') or img.get('data-src')
                if src:
                    images.append(src)
        return images