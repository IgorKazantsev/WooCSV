from .base import BaseParser

class WooCommerceParser(BaseParser):
    """Parser for WooCommerce product pages"""
    
    def get_title(self):
        print("DEBUG: WooCommerceParser.get_title() called")
        
        # Стандартный WooCommerce
        title = self.soup.find('h1', class_='product_title')
        if title:
            print(f"DEBUG: Found h1.product_title: {title.get_text(strip=True)}")
            return title.get_text(strip=True)
        
        # Elementor
        title = self.soup.find('h1', class_='elementor-product-title')
        if title:
            print(f"DEBUG: Found h1.elementor-product-title: {title.get_text(strip=True)}")
            return title.get_text(strip=True)
        
        # НЕСТАНДАРТНО: ищем h2 с классом product_title
        title = self.soup.find('h2', class_='product_title')
        if title:
            print(f"DEBUG: Found h2.product_title: {title.get_text(strip=True)}")
            return title.get_text(strip=True)
        
        # Любой h2 внутри .product, .summary, .entry-summary
        for container in self.soup.select('.product, .summary, .entry-summary'):
            h2 = container.find('h2')
            if h2 and h2.get_text(strip=True):
                print(f"DEBUG: Found h2 in container: {h2.get_text(strip=True)}")
                return h2.get_text(strip=True)
        
        # Самый простой fallback: первый h1 или h2
        title = self.soup.find('h1')
        if title:
            print(f"DEBUG: Found h1: {title.get_text(strip=True)}")
            return title.get_text(strip=True)
        
        title = self.soup.find('h2')
        if title:
            print(f"DEBUG: Found h2: {title.get_text(strip=True)}")
            return title.get_text(strip=True)
        
        print("DEBUG: No title found")
        return None
    
    def get_price(self):
        price = self.soup.find('p', class_='price')
        if price:
            return price.get_text(strip=True)
        return None
    
    def get_description(self):
        # Стандартные WooCommerce
        desc = self.soup.find('div', class_='woocommerce-product-details__short-description')
        if desc:
            return desc.get_text(strip=True)
        
        desc = self.soup.find('div', class_='product-short-description')
        if desc:
            return desc.get_text(strip=True)
        
        # Elementor
        desc = self.soup.find('div', class_='elementor-widget-container')
        if desc:
            text = desc.get_text(strip=True)
            # Исключаем куки-баннер
            if 'cookies' not in text.lower() and len(text) > 100:
                return text
        
        # WooCommerce tabs
        desc = self.soup.find('div', class_='woocommerce-tabs')
        if desc:
            return desc.get_text(strip=True)
        
        return None

    def clean_description(self, text):
        # Удаляем текст о cookies
        patterns = [
            r'We use cookies.*?Show more',
            r'Cookies.*?necessary',
            r'This website uses cookies.*?',
        ]
        for pattern in patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.DOTALL)
        return text.strip()
    
    def get_sku(self):
        sku = self.soup.find('span', class_='sku')
        return sku.get_text(strip=True) if sku else None
    
    def get_images(self):
        images = []
        gallery = self.soup.find('div', class_='woocommerce-product-gallery')
        if gallery:
            for img in gallery.find_all('img'):
                src = img.get('src') or img.get('data-src')
                if src:
                    images.append(src)
        return images