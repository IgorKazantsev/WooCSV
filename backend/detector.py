from Wappalyzer import Wappalyzer, WebPage
import requests

class PlatformDetector:
    def __init__(self):
        self.wappalyzer = Wappalyzer.latest()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def detect(self, html, url):
        """Определяет платформу по HTML и URL"""
        try:
            # WebPage requires headers parameter
            page = WebPage(url, html=html, headers=self.headers)
            technologies = self.wappalyzer.analyze(page)
            return technologies
        except Exception as e:
            print(f"Detection error: {e}")
            return {}
    
    def get_parser_type(self, technologies):
        """Возвращает имя парсера на основе технологий"""
        if 'WooCommerce' in technologies:
            return 'woocommerce'
        elif 'Shopify' in technologies:
            return 'shopify'
        elif 'Magento' in technologies:
            return 'magento'
        else:
            return 'generic'