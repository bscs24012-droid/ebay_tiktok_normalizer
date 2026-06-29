"""
eBay API Tester - Tests all API methods and shows detailed results
"""

import os
import sys
import django
import json
import time
from datetime import datetime

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebay_tiktok_normalizer.settings')
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
django.setup()

from normalizer.ebay_api import eBayAPIClient, eBayAPIError

# ANSI colors for better output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.CYAN}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.WHITE}{text}{Colors.END}")
    print(f"{Colors.CYAN}{'='*70}{Colors.END}")

def print_success(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.END}")

def print_result(text):
    print(f"{Colors.PURPLE}{text}{Colors.END}")

def test_store(store_name, client):
    """Test a specific store"""
    print_header(f"Testing Store: {store_name}")
    
    results = {
        'store_name': store_name,
        'method_1': {'success': False, 'count': 0, 'items': []},
        'method_2': {'success': False, 'count': 0, 'items': []},
        'method_3': {'success': False, 'count': 0, 'items': []},
        'method_4': {'success': False, 'count': 0, 'items': []},
    }
    
    # METHOD 1: filter=sellers:{store_name}
    print_info(f"Method 1: filter=sellers:{{{store_name}}}")
    try:
        params = {
            'q': ' ',
            'filter': f'sellers:{{{store_name}}}',
            'limit': 10,
            'sort': 'newlyListed'
        }
        response = client._make_request('GET', client.search_url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            items = data.get('itemSummaries', [])
            total = data.get('total', 0)
            results['method_1']['success'] = True
            results['method_1']['count'] = total
            results['method_1']['items'] = items
            print_success(f"Found {len(items)} items (Total: {total})")
            if items:
                print(f"  First item: {items[0].get('title', 'N/A')[:60]}...")
                print(f"  Seller: {items[0].get('seller', {}).get('username', 'N/A')}")
        else:
            print_error(f"Status: {response.status_code}")
            print(f"  {response.text[:200]}")
    except Exception as e:
        print_error(f"Failed: {str(e)}")
    
    time.sleep(0.5)
    
    # METHOD 2: q=store_name
    print_info(f"Method 2: q={store_name}")
    try:
        params = {
            'q': store_name,
            'limit': 10,
            'sort': 'newlyListed'
        }
        response = client._make_request('GET', client.search_url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            items = data.get('itemSummaries', [])
            total = data.get('total', 0)
            results['method_2']['success'] = True
            results['method_2']['count'] = total
            results['method_2']['items'] = items
            print_success(f"Found {len(items)} items (Total: {total})")
            if items:
                print(f"  First item: {items[0].get('title', 'N/A')[:60]}...")
                print(f"  Seller: {items[0].get('seller', {}).get('username', 'N/A')}")
        else:
            print_error(f"Status: {response.status_code}")
    except Exception as e:
        print_error(f"Failed: {str(e)}")
    
    time.sleep(0.5)
    
    # METHOD 3: q=seller:{store_name}
    print_info(f"Method 3: q=seller:{store_name}")
    try:
        params = {
            'q': f'seller:{store_name}',
            'limit': 10,
            'sort': 'newlyListed'
        }
        response = client._make_request('GET', client.search_url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            items = data.get('itemSummaries', [])
            total = data.get('total', 0)
            results['method_3']['success'] = True
            results['method_3']['count'] = total
            results['method_3']['items'] = items
            print_success(f"Found {len(items)} items (Total: {total})")
            if items:
                print(f"  First item: {items[0].get('title', 'N/A')[:60]}...")
                print(f"  Seller: {items[0].get('seller', {}).get('username', 'N/A')}")
        else:
            print_error(f"Status: {response.status_code}")
    except Exception as e:
        print_error(f"Failed: {str(e)}")
    
    time.sleep(0.5)
    
    # METHOD 4: Using get_store_items method
    print_info(f"Method 4: get_store_items('{store_name}')")
    try:
        result = client.get_store_items(store_name, limit=20)
        items = result.get('results', [])
        total = result.get('total', 0)
        results['method_4']['success'] = True
        results['method_4']['count'] = total
        results['method_4']['items'] = items
        print_success(f"Found {len(items)} items (Total: {total})")
        if items:
            print(f"  First item: {items[0].get('title', 'N/A')[:60]}...")
            print(f"  Seller: {items[0].get('seller', 'N/A')}")
    except Exception as e:
        print_error(f"Failed: {str(e)}")
    
    # Summary
    print_header(f"Summary for {store_name}")
    print(f"Method 1 (filter=sellers): {'✅' if results['method_1']['success'] else '❌'} - {results['method_1']['count']} items")
    print(f"Method 2 (q=store_name):   {'✅' if results['method_2']['success'] else '❌'} - {results['method_2']['count']} items")
    print(f"Method 3 (q=seller:store): {'✅' if results['method_3']['success'] else '❌'} - {results['method_3']['count']} items")
    print(f"Method 4 (get_store_items): {'✅' if results['method_4']['success'] else '❌'} - {results['method_4']['count']} items")
    
    return results


def test_product(item_id, client):
    """Test a specific product"""
    print_header(f"Testing Product: {item_id}")
    
    try:
        data = client.get_item(item_id)
        product = client.extract_basic_info(data)
        
        print_success("Product found!")
        print(f"  Title: {product.get('title', 'N/A')}")
        print(f"  Price: ${product.get('price', {}).get('value', 0)} {product.get('price', {}).get('currency', 'USD')}")
        print(f"  Brand: {product.get('brand', 'N/A')}")
        print(f"  Seller: {product.get('seller', {}).get('username', 'N/A')}")
        print(f"  Condition: {product.get('condition', 'N/A')}")
        print(f"  Images: {len(product.get('images', []))}")
        print(f"  Attributes: {len(product.get('attributes', {}))}")
        
        return {'success': True, 'product': product}
        
    except eBayAPIError as e:
        print_error(f"Product not found: {str(e)}")
        return {'success': False, 'error': str(e)}
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return {'success': False, 'error': str(e)}


def test_search(query, client):
    """Test a search query"""
    print_header(f"Testing Search: {query}")
    
    try:
        result = client.search_products(query, limit=10)
        items = result.get('results', [])
        total = result.get('total', 0)
        
        print_success(f"Found {len(items)} items (Total: {total})")
        
        for i, item in enumerate(items[:5], 1):
            print(f"  {i}. {item.get('title', 'N/A')[:60]}...")
            print(f"     Price: ${item.get('price', 0)} | Seller: {item.get('seller', 'N/A')}")
        
        return {'success': True, 'count': total, 'items': items}
        
    except Exception as e:
        print_error(f"Search failed: {str(e)}")
        return {'success': False, 'error': str(e)}


def main():
    print_header("eBay API Tester")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test stores
    test_stores = [
        'verizon',
        'apple', 
        'nike',
        'samsung',
        'bestbuy',
        'walmart',
        'cellularprofessor',
        'techstore'
    ]
    
    # Test products
    test_products = [
        '127803273701',  # Working product
        '168343744552',  # May not exist
        '137338191853',  # Working product
        '235674765095',  # Working product
    ]
    
    # Test searches
    test_searches = [
        'iphone 12',
        'nike shoes',
        'samsung galaxy'
    ]
    
    try:
        print_info("Creating eBay API client...")
        client = eBayAPIClient()
        print_success("Client created successfully")
        
        # Test Stores
        print_header("STORE TESTS")
        store_results = {}
        for store in test_stores:
            store_results[store] = test_store(store, client)
            time.sleep(1)
        
        # Test Products
        print_header("PRODUCT TESTS")
        product_results = {}
        for item_id in test_products:
            product_results[item_id] = test_product(item_id, client)
            time.sleep(0.5)
        
        # Test Searches
        print_header("SEARCH TESTS")
        search_results = {}
        for query in test_searches:
            search_results[query] = test_search(query, client)
            time.sleep(0.5)
        
        # Final Summary
        print_header("FINAL SUMMARY")
        
        print("\n📊 STORES SUMMARY:")
        working_stores = []
        non_working_stores = []
        for store, result in store_results.items():
            total = result['method_4']['count'] if result['method_4']['success'] else 0
            if total > 0:
                working_stores.append((store, total))
            else:
                non_working_stores.append(store)
        
        if working_stores:
            print_success(f"Working stores ({len(working_stores)}):")
            for store, count in sorted(working_stores, key=lambda x: x[1], reverse=True):
                print(f"  ✅ {store}: {count} items")
        
        if non_working_stores:
            print_error(f"Non-working stores ({len(non_working_stores)}):")
            for store in non_working_stores:
                print(f"  ❌ {store}")
        
        print("\n📦 PRODUCTS SUMMARY:")
        working_products = []
        for item_id, result in product_results.items():
            if result['success']:
                working_products.append(item_id)
            else:
                print_error(f"  ❌ {item_id}: {result.get('error', 'Unknown error')}")
        
        if working_products:
            print_success(f"Working products: {', '.join(working_products)}")
        
        print("\n🔍 SEARCH SUMMARY:")
        for query, result in search_results.items():
            if result['success']:
                print_success(f"  ✅ '{query}': {result['count']} results")
            else:
                print_error(f"  ❌ '{query}': {result.get('error', 'Unknown error')}")
        
        print_header("TEST COMPLETE")
        print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    except Exception as e:
        print_error(f"Fatal error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()