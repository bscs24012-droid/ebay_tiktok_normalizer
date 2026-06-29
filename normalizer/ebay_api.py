import requests
import json
import base64
import logging
import time
import re
from urllib.parse import urlparse, urljoin
from datetime import datetime, timedelta
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

class eBayAPIError(Exception):
    pass

class eBayAPIClient:
    """
    eBay API Client using Browse API only with full pagination support
    """
    
    DOMAIN_TO_MARKETPLACE = {
        'ebay.com': 'EBAY_US',
        'ebay.co.uk': 'EBAY_GB',
        'ebay.com.au': 'EBAY_AU',
        'ebay.de': 'EBAY_DE',
        'ebay.fr': 'EBAY_FR',
        'ebay.it': 'EBAY_IT',
        'ebay.es': 'EBAY_ES',
        'ebay.ca': 'EBAY_CA',
        'ebay.com.hk': 'EBAY_HK',
        'ebay.sg': 'EBAY_SG',
        'ebay.my': 'EBAY_MY',
        'ebay.ph': 'EBAY_PH',
        'ebay.pl': 'EBAY_PL',
        'ebay.nl': 'EBAY_NL',
        'ebay.be': 'EBAY_BE',
        'ebay.at': 'EBAY_AT',
        'ebay.ch': 'EBAY_CH',
        'ebay.ie': 'EBAY_IE',
    }
    
    ALL_MARKETPLACES = ['EBAY_US', 'EBAY_GB', 'EBAY_AU', 'EBAY_DE', 'EBAY_FR', 
                        'EBAY_IT', 'EBAY_ES', 'EBAY_CA', 'EBAY_HK', 'EBAY_SG']
    
    def __init__(self):
        self.app_id = settings.EBAY_APP_ID
        self.cert_id = settings.EBAY_CERT_ID
        
        if not all([self.app_id, self.cert_id]):
            raise eBayAPIError("eBay API credentials not configured")
        
        self.is_sandbox = 'SBX' in self.app_id
        
        if self.is_sandbox:
            self.auth_url = "https://api.sandbox.ebay.com/identity/v1/oauth2/token"
            self.base_url = "https://api.sandbox.ebay.com/buy/browse/v1"
        else:
            self.auth_url = "https://api.ebay.com/identity/v1/oauth2/token"
            self.base_url = "https://api.ebay.com/buy/browse/v1"
        
        self.search_url = f"{self.base_url}/item_summary/search"
        self.access_token = None
        self.token_expiry = None
        
        cached_token = cache.get('ebay_access_token')
        if cached_token:
            self.access_token = cached_token
            self.token_expiry = cache.get('ebay_token_expiry')
        else:
            self._get_access_token()
    
    def _get_access_token(self):
        """Get OAuth access token with caching"""
        credentials = f"{self.app_id}:{self.cert_id}"
        encoded_credentials = base64.b64encode(credentials.encode('utf-8')).decode('utf-8')
        
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Authorization': f'Basic {encoded_credentials}'
        }
        
        data = {
            'grant_type': 'client_credentials',
            'scope': 'https://api.ebay.com/oauth/api_scope'
        }
        
        try:
            response = requests.post(self.auth_url, headers=headers, data=data, timeout=10)
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data.get('access_token')
                expires_in = token_data.get('expires_in', 7200)
                self.token_expiry = datetime.now() + timedelta(seconds=expires_in - 300)
                
                cache.set('ebay_access_token', self.access_token, expires_in - 300)
                cache.set('ebay_token_expiry', self.token_expiry, expires_in - 300)
                
                logger.info("OAuth token obtained successfully")
                return self.access_token
            else:
                error_msg = f"Token error {response.status_code}: {response.text[:200]}"
                logger.error(error_msg)
                raise eBayAPIError(f"Failed to get access token: {error_msg}")
                
        except requests.exceptions.Timeout:
            raise eBayAPIError("Authentication request timed out")
        except Exception as e:
            raise eBayAPIError(f"Authentication failed: {str(e)}")
    
    def _get_headers(self, marketplace='EBAY_US'):
        if not self.access_token or (self.token_expiry and datetime.now() >= self.token_expiry):
            self._get_access_token()
        
        return {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.access_token}',
            'X-EBAY-C-MARKETPLACE-ID': marketplace
        }
    
    def _make_request(self, method, url, **kwargs):
        """Make API request with redirect handling and retry logic"""
        max_retries = 3
        retry_count = 0
        timeout = kwargs.pop('timeout', 30)
        max_redirects = 5
        
        while retry_count < max_retries:
            try:
                if 'headers' not in kwargs:
                    kwargs['headers'] = {}
                if 'X-EBAY-C-MARKETPLACE-ID' not in kwargs['headers']:
                    kwargs['headers']['X-EBAY-C-MARKETPLACE-ID'] = 'EBAY_US'
                
                headers = self._get_headers(kwargs['headers'].get('X-EBAY-C-MARKETPLACE-ID', 'EBAY_US'))
                kwargs['headers']['Authorization'] = headers['Authorization']
                kwargs['headers']['Content-Type'] = headers['Content-Type']
                
                kwargs['allow_redirects'] = False
                
                response = requests.request(method, url, timeout=timeout, **kwargs)
                
                redirect_count = 0
                current_url = url
                current_headers = kwargs.get('headers', {})
                
                while response.status_code in [301, 302, 303, 307, 308] and redirect_count < max_redirects:
                    redirect_url = response.headers.get('Location')
                    if not redirect_url:
                        break
                    
                    if redirect_url.startswith('/'):
                        redirect_url = urljoin(current_url, redirect_url)
                    
                    logger.info(f"🔄 Following redirect: {current_url} → {redirect_url}")
                    
                    if 'ebay.' in redirect_url:
                        for domain, marketplace in self.DOMAIN_TO_MARKETPLACE.items():
                            if domain in redirect_url:
                                current_headers['X-EBAY-C-MARKETPLACE-ID'] = marketplace
                                logger.info(f"📦 Updated marketplace to: {marketplace}")
                                break
                    
                    response = requests.request(
                        method, 
                        redirect_url, 
                        timeout=timeout,
                        headers=current_headers,
                        allow_redirects=False
                    )
                    current_url = redirect_url
                    redirect_count += 1
                
                if redirect_count >= max_redirects:
                    raise eBayAPIError(f"Too many redirects for {url}")
                
                if response.status_code == 429:
                    retry_after = int(response.headers.get('Retry-After', 5))
                    logger.warning(f"⏳ Rate limited. Waiting {retry_after} seconds...")
                    time.sleep(retry_after)
                    retry_count += 1
                    continue
                
                if response.status_code == 401:
                    logger.warning("🔑 Token expired, refreshing...")
                    self._get_access_token()
                    kwargs['headers']['Authorization'] = f'Bearer {self.access_token}'
                    retry_count += 1
                    continue
                
                if response.status_code >= 500:
                    wait_time = 2 ** retry_count
                    logger.warning(f"⚠️ Server error {response.status_code}, retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    retry_count += 1
                    continue
                
                return response
                
            except requests.exceptions.Timeout:
                wait_time = 2 ** retry_count
                logger.warning(f"⏰ Request timeout, retry {retry_count + 1}/{max_retries} in {wait_time}s")
                time.sleep(wait_time)
                retry_count += 1
                continue
                
            except requests.exceptions.ConnectionError:
                wait_time = 2 ** retry_count
                logger.warning(f"🔌 Connection error, retry {retry_count + 1}/{max_retries} in {wait_time}s")
                time.sleep(wait_time)
                retry_count += 1
                continue
                
            except Exception as e:
                logger.error(f"❌ Request error: {str(e)}")
                raise eBayAPIError(f"Request failed: {str(e)}")
        
        raise eBayAPIError(f"Max retries exceeded for {url}")
    
    def _get_marketplace_from_domain(self, url):
        """Extract marketplace from URL domain"""
        if not url:
            return 'EBAY_US'
        
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            if domain.startswith('www.'):
                domain = domain[4:]
            
            for key, value in self.DOMAIN_TO_MARKETPLACE.items():
                if key in domain:
                    return value
            return 'EBAY_US'
        except:
            return 'EBAY_US'
    
    def _normalize_item_id(self, item_id):
        """Normalize item ID to Browse API format"""
        item_id = str(item_id).strip()
        
        if 'ebay.' in item_id:
            var_match = re.search(r'var=(\d+)', item_id)
            if var_match:
                variation_id = var_match.group(1)
                match = re.search(r'/itm/(?:[^/]+/)?(\d+)', item_id)
                if match:
                    return f"v1|{match.group(1)}|{variation_id}"
            
            match = re.search(r'/itm/(?:[^/]+/)?(\d+)', item_id)
            if match:
                return f"v1|{match.group(1)}|0"
        
        if item_id.startswith('v1|'):
            return item_id
        
        if item_id.isdigit():
            return f"v1|{item_id}|0"
        
        if '|' in item_id:
            parts = item_id.split('|')
            numeric_parts = [p for p in parts if p.isdigit()]
            if len(numeric_parts) >= 2:
                return f"v1|{numeric_parts[0]}|{numeric_parts[1]}"
            if len(numeric_parts) == 1:
                return f"v1|{numeric_parts[0]}|0"
        
        return item_id
    
    def get_item(self, item_id):
        """Fetch single product with auto marketplace detection"""
        cache_key = f'item_{item_id}'
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        browse_id = self._normalize_item_id(item_id)
        if not browse_id:
            raise eBayAPIError(f"Invalid item ID: {item_id}")
        
        initial_marketplace = 'EBAY_US'
        if 'ebay.' in str(item_id):
            initial_marketplace = self._get_marketplace_from_domain(item_id)
        
        marketplaces_to_try = [initial_marketplace] + [m for m in self.ALL_MARKETPLACES if m != initial_marketplace]
        
        last_error = None
        
        for marketplace in marketplaces_to_try[:5]:
            try:
                logger.info(f"🔍 Trying marketplace: {marketplace} for item {browse_id}")
                url = f"{self.base_url}/item/{browse_id}"
                headers = self._get_headers(marketplace)
                
                response = self._make_request('GET', url, headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    logger.info(f"✅ Item found in marketplace: {marketplace}")
                    cache.set(cache_key, data, 3600)
                    return data
                elif response.status_code == 404:
                    logger.info(f"❌ Item not found in marketplace: {marketplace}")
                    continue
                else:
                    logger.warning(f"⚠️ Unexpected status {response.status_code} from {marketplace}")
                    continue
                    
            except eBayAPIError as e:
                last_error = e
                logger.warning(f"⚠️ Failed on {marketplace}: {str(e)}")
                continue
            except Exception as e:
                last_error = e
                continue
        
        if last_error:
            raise eBayAPIError(f"Item {item_id} not found: {str(last_error)}")
        else:
            raise eBayAPIError(f"Item {item_id} not found in any marketplace")
    
    def get_store_items(self, store_name, limit=50):
        """Get a single page of items from a store"""
        if not store_name:
            raise eBayAPIError("Store name is required")
        
        cache_key = f'store_page_{store_name}_{limit}'
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        headers = self._get_headers('EBAY_US')
        results = []
        
        try:
            logger.info(f"📦 Fetching store items: {store_name}")
            params = {
                'q': ' ',
                'filter': f'sellers:{{{store_name}}}',
                'limit': min(limit, 200),
                'sort': 'newlyListed'
            }
            
            response = self._make_request('GET', self.search_url, headers=headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                raw_items = data.get('itemSummaries', [])
                total = data.get('total', 0)
                logger.info(f"✅ Found {len(raw_items)} items (total: {total})")
                
                for item in raw_items:
                    price_info = item.get('price', {})
                    image_url = item.get('thumbnailImages', [{}])[0].get('imageUrl', '') or item.get('image', {}).get('imageUrl', '')
                    
                    results.append({
                        'item_id': item.get('itemId', ''),
                        'title': item.get('title', ''),
                        'price': float(price_info.get('value', 0)),
                        'currency': price_info.get('currency', 'USD'),
                        'image': image_url,
                        'condition': item.get('condition', ''),
                        'url': item.get('itemWebUrl', ''),
                        'seller': item.get('seller', {}).get('username', store_name)
                    })
                
                result = {'results': results, 'total': total}
                cache.set(cache_key, result, 300)
                return result
                
        except Exception as e:
            logger.warning(f"⚠️ Seller filter failed: {str(e)}")
        
        try:
            logger.info(f"📦 Fallback: searching for '{store_name}'")
            params = {
                'q': store_name,
                'limit': min(limit, 200),
                'sort': 'newlyListed'
            }
            
            response = self._make_request('GET', self.search_url, headers=headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                raw_items = data.get('itemSummaries', [])
                
                for item in raw_items:
                    seller = item.get('seller', {}).get('username', '').lower()
                    if store_name.lower() == seller or seller == store_name.lower():
                        price_info = item.get('price', {})
                        image_url = item.get('thumbnailImages', [{}])[0].get('imageUrl', '') or item.get('image', {}).get('imageUrl', '')
                        
                        results.append({
                            'item_id': item.get('itemId', ''),
                            'title': item.get('title', ''),
                            'price': float(price_info.get('value', 0)),
                            'currency': price_info.get('currency', 'USD'),
                            'image': image_url,
                            'condition': item.get('condition', ''),
                            'url': item.get('itemWebUrl', ''),
                            'seller': item.get('seller', {}).get('username', store_name)
                        })
                
                result = {'results': results, 'total': len(results)}
                cache.set(cache_key, result, 300)
                return result
                
        except Exception as e:
            logger.warning(f"⚠️ Fallback search failed: {str(e)}")
        
        result = {'results': [], 'total': 0}
        cache.set(cache_key, result, 300)
        return result
    
    def get_all_store_items(self, store_name, max_items=None, page_size=100):
        """Get ALL items from a store with full pagination"""
        if not store_name:
            raise eBayAPIError("Store name is required")
        
        logger.info(f"📦 Getting ALL items from store: {store_name}")
        
        all_items = []
        offset = 0
        total_items = None
        page_num = 1
        
        while True:
            try:
                logger.info(f"📄 Fetching page {page_num} (offset: {offset})")
                
                result = self.get_store_items(store_name, page_size)
                items = result.get('results', [])
                total = result.get('total', 0)
                
                if total_items is None:
                    total_items = total
                    logger.info(f"📊 Total items available: {total_items}")
                
                if not items:
                    logger.info("✅ No more items found")
                    break
                
                all_items.extend(items)
                logger.info(f"✅ Page {page_num}: got {len(items)} items (total: {len(all_items)})")
                
                if max_items and len(all_items) >= max_items:
                    logger.info(f"✅ Reached max_items limit: {max_items}")
                    all_items = all_items[:max_items]
                    break
                
                if total_items and len(all_items) >= total_items:
                    logger.info(f"✅ Retrieved all {total_items} items")
                    break
                
                if len(items) < page_size:
                    logger.info("✅ Got fewer items than page size, assuming complete")
                    break
                
                offset += page_size
                page_num += 1
                
                if page_num % 5 == 0:
                    logger.info("⏳ Rate limiting... waiting 1 second")
                    time.sleep(1)
                
            except Exception as e:
                logger.error(f"❌ Error on page {page_num}: {str(e)}")
                break
        
        logger.info(f"🎉 Total items retrieved: {len(all_items)}")
        return all_items
    
    def search_products(self, query, limit=50):
        """Search products with pagination"""
        cache_key = f'search_{query}_{limit}'
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        params = {
            'q': query,
            'limit': min(limit, 200)
        }
        
        try:
            response = self._make_request('GET', self.search_url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                results = []
                for item in data.get('itemSummaries', []):
                    results.append({
                        'item_id': item.get('itemId'),
                        'title': item.get('title'),
                        'price': item.get('price', {}).get('value', 0),
                        'currency': item.get('price', {}).get('currency', 'USD'),
                        'image': item.get('image', {}).get('imageUrl', ''),
                        'condition': item.get('condition', ''),
                        'url': item.get('itemWebUrl', ''),
                        'seller': item.get('seller', {}).get('username', '')
                    })
                
                total = data.get('total', 0)
                result = {'results': results, 'total': total}
                cache.set(cache_key, result, 300)
                return result
            else:
                return {'results': [], 'total': 0}
                
        except Exception as e:
            logger.error(f"❌ Search error: {str(e)}")
            return {'results': [], 'total': 0}
    
    def extract_basic_info(self, item_data):
        """Extract product information"""
        return {
            'item_id': item_data.get('itemId', ''),
            'title': item_data.get('title', ''),
            'price': {
                'value': float(item_data.get('price', {}).get('value', 0)),
                'currency': item_data.get('price', {}).get('currency', 'USD')
            },
            'condition': item_data.get('condition', ''),
            'brand': self._extract_brand(item_data),
            'images': self._extract_images(item_data),
            'seller': {
                'username': item_data.get('seller', {}).get('username', ''),
                'feedback_score': item_data.get('seller', {}).get('feedbackPercentage', '')
            },
            'category_id': item_data.get('categoryId', ''),
            'category_name': item_data.get('categoryPath', ''),
            'attributes': self._extract_attributes(item_data),
            'description': item_data.get('description', ''),
            'url': item_data.get('itemWebUrl', ''),
            'quantity': item_data.get('quantity', 1)
        }
    
    def _extract_brand(self, item_data):
        aspects = item_data.get('localizedAspects', [])
        for aspect in aspects:
            if aspect.get('name', '').lower() == 'brand':
                return aspect.get('value', '')
        
        title = item_data.get('title', '')
        common_brands = ['Apple', 'Samsung', 'Sony', 'LG', 'Microsoft', 'Dell',
                        'HP', 'Lenovo', 'Asus', 'Acer', 'Nike', 'Adidas']
        for brand in common_brands:
            if brand.lower() in title.lower():
                return brand
        return 'Unbranded'
    
    def _extract_images(self, item_data):
        images = []
        primary = item_data.get('image', {}).get('imageUrl', '')
        if primary:
            images.append(primary)
        additional = item_data.get('additionalImages', [])
        for img in additional:
            url = img.get('imageUrl', '')
            if url and url not in images:
                images.append(url)
        return images
    
    def _extract_attributes(self, item_data):
        attributes = {}
        aspects = item_data.get('localizedAspects', [])
        for aspect in aspects:
            name = aspect.get('name', '')
            value = aspect.get('value', '')
            if name and value:
                attributes[name.lower().replace(' ', '_')] = value
        return attributes