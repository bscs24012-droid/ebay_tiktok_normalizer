"""
TikTok Shop Product Normalizer
Transforms eBay product data into TikTok Shop Create Product API format
"""

import re
import json
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class TikTokNormalizer:
    """
    Normalizes eBay product data for TikTok Shop Create Product API
    
    Output format matches TikTok's POST /api/v1/product/create endpoint
    """
    
    CATEGORY_MAPPING = {
        '9355': 'electronics_mobile_phones',
        '15032': 'electronics_tablets',
        '58058': 'electronics_laptops',
        '293': 'electronics_headphones',
        '267': 'electronics_accessories',
        '172008': 'electronics_earphones',
        '3944': 'electronics_wearable',
        '11450': 'clothing_men_top',
        '15724': 'clothing_women_top',
        '11495': 'clothing_men_bottom',
        '15723': 'clothing_women_bottom',
        '11476': 'clothing_men_outerwear',
        '15725': 'clothing_women_outerwear',
        '57988': 'footwear_shoes',
        '3034': 'footwear_boots',
        '3035': 'footwear_sneakers',
        '29108': 'accessories_bags',
        '3892': 'accessories_jewelry',
        '26395': 'home_living_home_decor',
        '57349': 'home_living_kitchen',
        '57230': 'home_living_furniture',
        '31750': 'beauty_skincare',
        '31749': 'beauty_makeup',
        '31748': 'beauty_haircare',
        '1249': 'sports_outdoors',
        '888': 'sports_fitness',
        '11232': 'toys_games_toys',
        '26396': 'health_wellness',
        '267': 'automotive_parts',
    }
    
    ATTRIBUTE_MAPPING = {
        'brand': 'brand',
        'color': 'color',
        'colour': 'color',
        'storage_capacity': 'storage',
        'storage': 'storage',
        'memory': 'storage',
        'model': 'model',
        'size': 'size',
        'material': 'material',
        'gender': 'gender',
        'condition': 'condition',
        'pattern': 'pattern',
        'sleeve_length': 'sleeve_length',
        'neckline': 'neckline',
        'fit': 'fit',
        'length': 'length',
        'width': 'width',
        'height': 'height',
        'weight': 'weight',
        'battery_capacity': 'battery_capacity',
        'screen_size': 'screen_size',
        'resolution': 'resolution',
        'processor': 'processor',
        'ram': 'ram',
        'os': 'operating_system',
        'connectivity': 'connectivity',
        'compatibility': 'compatibility',
        'input_voltage': 'input_voltage',
        'output_current': 'output_current',
    }
    
    def __init__(self):
        self.errors = []
        self.warnings = []
    
    def normalize(self, ebay_product: Dict[str, Any]) -> Dict[str, Any]:
        """Main normalization method"""
        self.errors = []
        self.warnings = []
        
        try:
            title = ebay_product.get('title', '')
            description = ebay_product.get('description', '')
            price_info = ebay_product.get('price', {})
            images = ebay_product.get('images', [])
            attributes = ebay_product.get('attributes', {})
            category_id = ebay_product.get('category_id', '')
            category_name = ebay_product.get('category_name', '')
            
            tiktok_product = {
                'name': self._normalize_title(title),
                'description': self._normalize_description(description),
                'brand': self._normalize_brand(ebay_product),
                'category_id': self._map_category(category_id, category_name),
                'price': self._normalize_price(price_info),
                'currency': self._normalize_currency(price_info),
                'stock': self._normalize_quantity(ebay_product),
                'images': self._normalize_images(images),
                'attributes': self._normalize_attributes(attributes),
                'shipping': self._normalize_shipping(ebay_product),
                'sku': self._generate_sku(ebay_product),
                'condition': self._normalize_condition(ebay_product),
                'metadata': {
                    'source': 'eBay',
                    'original_item_id': ebay_product.get('item_id', ''),
                    'original_url': ebay_product.get('url', ''),
                    'seller': ebay_product.get('seller', {}).get('username', ''),
                }
            }
            
            video_url = ebay_product.get('video_url', '')
            if video_url:
                tiktok_product['video'] = video_url
            
            self._validate(tiktok_product)
            return tiktok_product
            
        except Exception as e:
            logger.error(f"Normalization failed: {str(e)}")
            self.errors.append(str(e))
            return {'error': str(e), 'original_data': ebay_product}
    
    def _normalize_title(self, title: str) -> str:
        if not title:
            self.warnings.append("No title found")
            return ''
        
        clutter_patterns = [
            r'\s*-\s*eBay', r'\s*-\s*Free Shipping',
            r'\s*-\s*Fast Shipping', r'\s*-\s*Great Deal',
            r'\s*-\s*Best Price', r'\s*-\s*Brand New',
            r'\([^)]*auction[^)]*\)', r'\([^)]*bid[^)]*\)',
            r'\s*-\s*[A-Z]{2,}\s*$',
        ]
        
        for pattern in clutter_patterns:
            title = re.sub(pattern, '', title, flags=re.IGNORECASE)
        
        title = re.sub(r'\s+', ' ', title).strip()
        
        if len(title) > 100:
            title = title[:97] + '...'
            self.warnings.append("Title truncated to 100 characters")
        
        return title
    
    def _normalize_description(self, description: str) -> str:
        if not description:
            self.warnings.append("No description found")
            return ''
        
        description = re.sub(r'<[^>]+>', ' ', description)
        description = re.sub(r'Brand New|Authentic|Original|Free Shipping', '', description, flags=re.IGNORECASE)
        description = re.sub(r'\s+', ' ', description).strip()
        
        if len(description) > 5000:
            description = description[:4997] + '...'
            self.warnings.append("Description truncated to 5000 characters")
        
        return description
    
    def _normalize_brand(self, product: Dict[str, Any]) -> str:
        brand = product.get('brand', '')
        
        if not brand:
            title = product.get('title', '')
            brand = self._extract_brand_from_title(title)
        
        if not brand:
            brand = 'Unbranded'
            self.warnings.append("No brand found, using 'Unbranded'")
        
        return brand
    
    def _extract_brand_from_title(self, title: str) -> str:
        common_brands = [
            'Apple', 'Samsung', 'Sony', 'LG', 'Microsoft', 'Dell',
            'HP', 'Lenovo', 'Asus', 'Acer', 'Nike', 'Adidas',
            'Google', 'Amazon', 'Bose', 'Canon', 'Nikon', 'Panasonic',
            'Philips', 'Razer', 'Logitech', 'Intel', 'AMD', 'NVIDIA',
            'MSI', 'Gigabyte', 'ASRock', 'Corsair', 'Kingston', 'Seagate',
            'Western Digital', 'TP-Link', 'Netgear', 'Linksys',
            'KitchenAid', 'Cuisinart', 'Hamilton Beach', 'Black+Decker'
        ]
        
        for brand in common_brands:
            if brand.lower() in title.lower():
                return brand
        
        return ''
    
    def _map_category(self, category_id: str, category_name: str) -> str:
        if category_id in self.CATEGORY_MAPPING:
            return self.CATEGORY_MAPPING[category_id]
        
        if category_name:
            category_name_lower = category_name.lower()
            
            if 'phone' in category_name_lower or 'cell' in category_name_lower:
                return 'electronics_mobile_phones'
            elif 'laptop' in category_name_lower or 'notebook' in category_name_lower:
                return 'electronics_laptops'
            elif 'tablet' in category_name_lower:
                return 'electronics_tablets'
            elif 'headphone' in category_name_lower or 'earphone' in category_name_lower:
                return 'electronics_headphones'
            elif 'accessory' in category_name_lower:
                return 'electronics_accessories'
            elif 'shirt' in category_name_lower or 't-shirt' in category_name_lower:
                return 'clothing_men_top'
            elif 'pants' in category_name_lower or 'jeans' in category_name_lower:
                return 'clothing_men_bottom'
            elif 'jacket' in category_name_lower or 'coat' in category_name_lower:
                return 'clothing_men_outerwear'
            elif 'shoe' in category_name_lower or 'sneaker' in category_name_lower:
                return 'footwear_shoes'
            elif 'boot' in category_name_lower:
                return 'footwear_boots'
            elif 'bag' in category_name_lower or 'backpack' in category_name_lower:
                return 'accessories_bags'
            elif 'watch' in category_name_lower:
                return 'accessories_watches'
            elif 'jewelry' in category_name_lower:
                return 'accessories_jewelry'
            elif 'home' in category_name_lower or 'decor' in category_name_lower:
                return 'home_living_home_decor'
            elif 'kitchen' in category_name_lower:
                return 'home_living_kitchen'
            elif 'furniture' in category_name_lower:
                return 'home_living_furniture'
            elif 'skincare' in category_name_lower:
                return 'beauty_skincare'
            elif 'makeup' in category_name_lower:
                return 'beauty_makeup'
            elif 'sports' in category_name_lower or 'outdoors' in category_name_lower:
                return 'sports_outdoors'
            elif 'fitness' in category_name_lower:
                return 'sports_fitness'
        
        self.warnings.append(f"Category not mapped: {category_id} - {category_name}")
        return 'general_products'
    
    def _normalize_price(self, price_info: Dict[str, Any]) -> float:
        price = price_info.get('value', 0)
        
        try:
            price = float(price)
            if price <= 0:
                self.warnings.append(f"Price is zero or negative: {price}")
            return price
        except (ValueError, TypeError):
            self.warnings.append(f"Invalid price: {price}")
            return 0.0
    
    def _normalize_currency(self, price_info: Dict[str, Any]) -> str:
        return price_info.get('currency', 'USD').upper()
    
    def _normalize_quantity(self, product: Dict[str, Any]) -> int:
        quantity = product.get('quantity', 0)
        
        try:
            quantity = int(quantity)
            if quantity <= 0:
                self.warnings.append(f"Quantity is zero or negative: {quantity}, defaulting to 10")
                return 10
            return quantity
        except (ValueError, TypeError):
            self.warnings.append(f"Invalid quantity: {quantity}, defaulting to 10")
            return 10
    
    def _normalize_images(self, images: List[str]) -> List[str]:
        if not images:
            self.warnings.append("No images found")
            return []
        
        if len(images) > 10:
            self.warnings.append(f"Too many images ({len(images)}), keeping first 10")
            return images[:10]
        
        return images
    
    def _normalize_attributes(self, attributes: Dict[str, Any]) -> Dict[str, str]:
        normalized = {}
        
        for key, value in attributes.items():
            mapped_key = self.ATTRIBUTE_MAPPING.get(key.lower(), key.lower())
            cleaned_value = self._clean_attribute_value(value)
            
            if cleaned_value:
                normalized[mapped_key] = cleaned_value
        
        return normalized
    
    def _clean_attribute_value(self, value: Any) -> str:
        if not value:
            return ''
        
        value = str(value).strip()
        value = re.sub(r'\s+', ' ', value)
        return value
    
    def _normalize_shipping(self, product: Dict[str, Any]) -> Dict[str, Any]:
        weight = 0.5
        length = 15
        width = 10
        height = 2
        
        attributes = product.get('attributes', {})
        if 'weight' in attributes:
            try:
                weight = float(attributes['weight'])
            except:
                pass
        
        return {
            'weight': weight,
            'dimensions': {
                'length': length,
                'width': width,
                'height': height
            }
        }
    
    def _generate_sku(self, product: Dict[str, Any]) -> str:
        item_id = product.get('item_id', '')
        if item_id:
            return f"EB-{item_id}"
        
        title = product.get('title', '')
        if title:
            sku = re.sub(r'[^a-zA-Z0-9]', '', title[:20]).upper()
            return f"EB-{sku}"
        
        return f"EB-{id(product)}"
    
    def _normalize_condition(self, product: Dict[str, Any]) -> str:
        condition = product.get('condition', '').lower()
        
        condition_map = {
            'new': 'new',
            'brand new': 'new',
            'new without tags': 'new',
            'new with tags': 'new',
            'like new': 'used',
            'excellent': 'used',
            'very good': 'used',
            'good': 'used',
            'acceptable': 'used',
            'used': 'used',
            'refurbished': 'refurbished',
            'seller refurbished': 'refurbished',
            'manufacturer refurbished': 'refurbished',
            'not specified': 'new',
        }
        
        for key, value in condition_map.items():
            if key in condition:
                return value
        
        return 'new'
    
    def _validate(self, tiktok_product: Dict[str, Any]) -> bool:
        required_fields = ['name', 'price', 'images']
        missing_fields = []
        
        for field in required_fields:
            value = tiktok_product.get(field)
            if not value or (isinstance(value, list) and not value):
                missing_fields.append(field)
        
        if missing_fields:
            self.errors.append(f"Missing required fields: {', '.join(missing_fields)}")
            return False
        
        if tiktok_product.get('price', 0) <= 0:
            self.errors.append("Price must be greater than 0")
            return False
        
        return True
    
    def get_errors(self) -> List[str]:
        return self.errors
    
    def get_warnings(self) -> List[str]:
        return self.warnings
    
    def to_json(self, tiktok_product: Dict[str, Any]) -> str:
        product_copy = tiktok_product.copy()
        product_copy.pop('metadata', None)
        return json.dumps(product_copy, indent=2)