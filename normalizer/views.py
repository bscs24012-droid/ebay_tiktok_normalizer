from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.cache import cache_page
import logging
import urllib.parse
from .utils import detect_url_type
from .ebay_api import eBayAPIClient, eBayAPIError
from .tiktok_normalizer import TikTokNormalizer

logger = logging.getLogger(__name__)


def detect_input_type(user_input):
    user_input = user_input.strip()
    
    if user_input.startswith('http'):
        url_type, identifier = detect_url_type(user_input)
        if url_type == 'product':
            return 'product', identifier
        elif url_type == 'store':
            return 'store', identifier
        else:
            return 'search', user_input
    
    if user_input.isdigit():
        return 'product', user_input
    
    return 'search', user_input


def index(request):
    return render(request, 'normalizer/index.html')


def process_input(request):
    if request.method != 'POST':
        return redirect('normalizer:index')
    
    user_input = request.POST.get('ebay_url', '').strip()
    
    if not user_input:
        return render(request, 'normalizer/index.html', {
            'error': 'Please enter a valid eBay URL, store name, or search term.'
        })
    
    input_type, identifier = detect_input_type(user_input)
    logger.info(f"Input Type: {input_type}, Identifier: {identifier}")
    
    if input_type == 'product':
        return redirect('normalizer:product_detail', identifier=identifier)
    elif input_type == 'store':
        return redirect('normalizer:store_products', identifier=identifier)
    else:
        encoded_query = urllib.parse.quote(user_input, safe='')
        return redirect('normalizer:search_products', query=encoded_query)


@cache_page(60 * 15)
def product_detail(request, identifier):
    try:
        client = eBayAPIClient()
        item_data = client.get_item(identifier)
        product_info = client.extract_basic_info(item_data)
        
        return render(request, 'normalizer/product_result.html', {
            'product': product_info,
            'identifier': identifier,
            'source': 'eBay Browse API'
        })
        
    except eBayAPIError as e:
        logger.error(f"eBay API error: {str(e)}")
        return render(request, 'normalizer/index.html', {
            'error': f'Error: {str(e)}'
        })
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return render(request, 'normalizer/index.html', {
            'error': f'Unexpected error: {str(e)}'
        })


def store_products(request, identifier):
    store_name = identifier
    
    try:
        client = eBayAPIClient()
        result = client.get_store_items(store_name, limit=50)
        products = result.get('results', [])
        total = result.get('total', 0)
        
        return render(request, 'normalizer/store_result.html', {
            'store_name': store_name,
            'products': products,
            'total_count': total if total > 0 else len(products),
            'source': 'eBay Browse API'
        })
        
    except Exception as e:
        logger.error(f"Store error: {str(e)}")
        return render(request, 'normalizer/index.html', {
            'error': f'Error fetching store products: {str(e)}'
        })


def store_all_products(request, store_name):
    try:
        client = eBayAPIClient()
        products = client.get_all_store_items(store_name, max_items=None, page_size=100)
        
        return render(request, 'normalizer/store_result.html', {
            'store_name': store_name,
            'products': products,
            'total_count': len(products),
            'show_all': True,
            'source': 'eBay Browse API (All Products)'
        })
        
    except Exception as e:
        logger.error(f"Store all error: {str(e)}")
        return render(request, 'normalizer/index.html', {
            'error': f'Error fetching all store products: {str(e)}'
        })


def search_products(request, query):
    decoded_query = urllib.parse.unquote(query)
    
    try:
        client = eBayAPIClient()
        result = client.search_products(decoded_query, limit=20)
        products = result.get('results', [])
        total = result.get('total', 0)
        
        return render(request, 'normalizer/search_result.html', {
            'search_term': decoded_query,
            'products': products,
            'total_count': total if total > 0 else len(products),
            'source': 'eBay Search API'
        })
        
    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        return render(request, 'normalizer/index.html', {
            'error': f'Search failed: {str(e)}'
        })


def normalize_for_tiktok(request, item_id):
    try:
        client = eBayAPIClient()
        item_data = client.get_item(item_id)
        product_info = client.extract_basic_info(item_data)
        
        normalizer = TikTokNormalizer()
        tiktok_product = normalizer.normalize(product_info)
        
        return render(request, 'normalizer/normalized_result.html', {
            'product': product_info,
            'tiktok_product': tiktok_product,
            'errors': normalizer.get_errors(),
            'warnings': normalizer.get_warnings(),
            'identifier': item_id,
        })
        
    except eBayAPIError as e:
        logger.error(f"eBay API error: {str(e)}")
        return render(request, 'normalizer/index.html', {
            'error': f'Error fetching product: {str(e)}'
        })
    except Exception as e:
        logger.error(f"Normalization error: {str(e)}")
        return render(request, 'normalizer/index.html', {
            'error': f'Normalization failed: {str(e)}'
        })