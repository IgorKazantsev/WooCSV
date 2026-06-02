from typing import Dict, Any
from data_cleaner import DataCleaner

class ProductMapper:
    """Map ProductData to Product model fields"""
    
    @staticmethod
    def map_to_product(product_data: Dict[str, Any], batch_id: int, bronze_id: int, user_id: int = 1) -> Dict[str, Any]:
        """Convert ProductData dict to Product model fields"""
        
        cleaner = DataCleaner()
        
        # Helper for lists to comma string
        def list_to_str(items):
            if isinstance(items, list):
                return ','.join([str(i) for i in items if i])
            return items
        
        return {
            # Foreign keys
            'batch_id': batch_id,
            'bronze_file_id': bronze_id,
            'user_id': user_id,
            
            # Source
            'source_url': cleaner.clean_url(product_data.get('source_url')),
            
            # Basic info
            'SKU': cleaner.clean_sku(product_data.get('sku')),
            'name': cleaner.clean_name(product_data.get('name')),
            'Description': cleaner.clean_text(product_data.get('description'), 5000),
            'Short_description': cleaner.clean_text(product_data.get('short_description'), 500),
            
            # Prices
            'Regular_price': cleaner.clean_price(product_data.get('regular_price')),
            'Sale_price': cleaner.clean_price(product_data.get('sale_price')),
            'Date_sale_price_starts': product_data.get('sale_price_start'),
            'Date_sale_price_ends': product_data.get('sale_price_end'),
            
            # Stock
            'In_stock': product_data.get('in_stock', 1),
            'Stock': product_data.get('stock_quantity'),
            'Low_stock_amount': product_data.get('low_stock_amount'),
            'Backorders_allowed': product_data.get('backorders_allowed', 'no'),
            'Sold_individually': product_data.get('sold_individually', 0),
            
            # Tax
            'Tax_status': product_data.get('tax_status', 'taxable'),
            'Tax_class': product_data.get('tax_class'),
            
            # Shipping
            'Weight_kg': product_data.get('weight_kg'),
            'Length_cm': product_data.get('length_cm'),
            'Width_cm': product_data.get('width_cm'),
            'Height_cm': product_data.get('height_cm'),
            'Shipping_class': product_data.get('shipping_class'),
            
            # Images & Downloads
            'Images': list_to_str(product_data.get('images')),
            'Download_limit': product_data.get('download_limit'),
            'Download_expiry_days': product_data.get('download_expiry_days'),
            
            # Categories & Tags
            'Categories': list_to_str(product_data.get('categories')),
            'Tags': list_to_str(product_data.get('tags')),
            
            # Related products
            'Upsells': list_to_str(product_data.get('upsells')),
            'Cross_sells': list_to_str(product_data.get('cross_sells')),
            'Grouped_products': list_to_str(product_data.get('grouped_products')),
            'Parent': product_data.get('parent_sku'),
            
            # Product type
            'Type': product_data.get('product_type', 'simple'),
            'External_URL': product_data.get('external_url'),
            'Button_text': product_data.get('button_text'),
            
            # Visibility
            'Published': product_data.get('published', 0),
            'Is_featured': product_data.get('featured', 0),
            'Visibility_in_catalog': product_data.get('visibility', 'visible'),
            'Allow_customer_reviews': product_data.get('allow_reviews', 1),
            
            # Default values
            'Position': 0,
        }