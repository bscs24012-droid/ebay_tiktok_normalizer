import re
from urllib.parse import urlparse

def detect_url_type(url):
    """Detect whether a URL is a product URL, store URL, or store name"""
    if not url:
        return 'unknown', None
    
    url = url.strip()
    
    if not url.startswith('http'):
        if url.isdigit():
            return 'product', url
        return 'store', url
    
    parsed_url = urlparse(url)
    path = parsed_url.path
    
    if '/itm/' in path:
        match = re.search(r'/itm/(?:[^/]+/)?(\d+)', path)
        if match:
            return 'product', match.group(1)
    
    if '/str/' in path:
        match = re.search(r'/str/([^/?#]+)', path)
        if match:
            return 'store', match.group(1)
    
    if '/sch/' in path and 'seller=' in parsed_url.query:
        match = re.search(r'seller=([^&]+)', parsed_url.query)
        if match:
            return 'store', match.group(1)
    
    return 'unknown', None