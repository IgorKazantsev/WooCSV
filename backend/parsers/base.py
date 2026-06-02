from abc import ABC, abstractmethod
from bs4 import BeautifulSoup
import requests

class BaseParser(ABC):
    def __init__(self, url):
        self.url = url
        self.soup = None
        self.html = None
    
    def fetch(self):
        response = requests.get(self.url, timeout=10, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        response.raise_for_status()
        self.html = response.text
        self.soup = BeautifulSoup(self.html, 'html.parser')
        return self
    
    @classmethod
    def from_html(cls, html, url):
        """Create parser from already fetched HTML"""
        parser = cls(url)
        parser.html = html
        parser.soup = BeautifulSoup(html, 'html.parser')
        return parser
    

    @abstractmethod
    def get_title(self):
        pass
    
    @abstractmethod
    def get_price(self):
        pass
    
    @abstractmethod
    def get_description(self):
        pass
    
    @abstractmethod
    def get_sku(self):
        pass
    
    @abstractmethod
    def get_images(self):
        pass
    
    def extract(self):
        return {
            'title': self.get_title(),
            'price': self.get_price(),
            'description': self.get_description(),
            'sku': self.get_sku(),
            'images': self.get_images(),
            'url': self.url
        }