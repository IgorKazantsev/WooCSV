from .woocommerce import WooCommerceParser
from .shopify import ShopifyParser
from .generic import GenericParser

class ParserFactory:
    """Factory that selects parser based on detected platform"""
    
    PARSER_MAP = {
        'woocommerce': WooCommerceParser,
        'shopify': ShopifyParser,
        'generic': GenericParser,
        # Add more parsers here
    }
    
    @classmethod
    def get_parser(cls, parser_type, html=None, url=None):
        """Returns parser instance by type"""
        parser_class = cls.PARSER_MAP.get(parser_type, GenericParser)
        
        if html:
            # If we already have HTML, pass it directly
            return parser_class.from_html(html, url)
        else:
            # Otherwise fetch from URL
            return parser_class(url)
    
    @classmethod
    def create_parser_from_detection(cls, html, url, detected_technologies):
        """Creates parser based on detected technologies"""
        parser_type = cls._detect_parser_type(detected_technologies)
        return cls.get_parser(parser_type, html=html, url=url)
    
    @classmethod
    def _detect_parser_type(cls, technologies, *args, **kwargs):
        url = kwargs.get('url', '')
        if 'WooCommerce' in technologies:
            return 'woocommerce'
        if 'Shopify' in technologies:
            return 'shopify'
        if 'WordPress' in technologies and '/product/' in url:
            return 'woocommerce'
        if 'WordPress' in technologies:
            return 'generic'
        return 'generic'
        
        # WordPress без WooCommerce
        if 'WordPress' in technologies:
            return 'generic'
        
        return 'generic'