"""
Test a single eBay item using the API
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebay_tiktok_normalizer.settings')
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
django.setup()

from normalizer.ebay_api import eBayAPIClient, eBayAPIError

def test_item(item_id):
    """Test a specific item ID"""
    
    print(f"\n{'='*60}")
    print(f"Testing Item ID: {item_id}")
    print('='*60)
    
    try:
        print("Creating eBay API client...")
        client = eBayAPIClient()
        print("✅ Client created successfully")
        
        print(f"\nFetching item: {item_id}...")
        data = client.get_item(item_id)
        
        print("\n✅ ITEM FOUND!\n")
        print(f"Item ID: {data.get('itemId', 'N/A')}")
        print(f"Title: {data.get('title', 'N/A')}")
        
        price_info = data.get('price', {})
        print(f"Price: ${price_info.get('value', 0)} {price_info.get('currency', 'USD')}")
        
        print(f"Condition: {data.get('condition', 'N/A')}")
        
        seller = data.get('seller', {})
        print(f"Seller: {seller.get('username', 'N/A')}")
        
        print(f"Category: {data.get('categoryPath', 'N/A')}")
        
        images = []
        primary = data.get('image', {}).get('imageUrl', '')
        if primary:
            images.append(primary)
        additional = data.get('additionalImages', [])
        for img in additional:
            url = img.get('imageUrl', '')
            if url:
                images.append(url)
        print(f"Images: {len(images)}")
        
        aspects = data.get('localizedAspects', [])
        print(f"Attributes: {len(aspects)}")
        if aspects:
            print("  First 5 attributes:")
            for aspect in aspects[:5]:
                print(f"    - {aspect.get('name', 'N/A')}: {aspect.get('value', 'N/A')}")
        
        # Extract with our normalizer
        print("\n" + "="*60)
        print("EXTRACTED PRODUCT DATA (Normalized)")
        print("="*60)
        
        product = client.extract_basic_info(data)
        
        print(f"Product Name: {product.get('title', 'N/A')}")
        print(f"Brand: {product.get('brand', 'N/A')}")
        print(f"Price: ${product.get('price', {}).get('value', 0)} {product.get('price', {}).get('currency', 'USD')}")
        print(f"Condition: {product.get('condition', 'N/A')}")
        print(f"Seller: {product.get('seller', {}).get('username', 'N/A')}")
        print(f"Category: {product.get('category_name', 'N/A')}")
        print(f"Images: {len(product.get('images', []))}")
        print(f"Attributes: {len(product.get('attributes', {}))}")
        
        if product.get('attributes'):
            print("  Attributes:")
            for key, value in list(product.get('attributes', {}).items())[:5]:
                print(f"    - {key}: {value}")
        
        return {'success': True, 'data': data, 'product': product}
        
    except eBayAPIError as e:
        print(f"\n❌ eBay API Error: {str(e)}")
        return {'success': False, 'error': str(e)}
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        return {'success': False, 'error': str(e)}


if __name__ == "__main__":
    # Test the specific item ID
    item_id = "8001712794285"
    result = test_item(item_id)
    
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    if result.get('success'):
        print("✅ Item is valid and accessible via eBay API!")
        print(f"   Product: {result.get('product', {}).get('title', 'N/A')[:50]}...")
        print(f"   Price: ${result.get('product', {}).get('price', {}).get('value', 0)}")
        print(f"   Seller: {result.get('product', {}).get('seller', {}).get('username', 'N/A')}")
    else:
        print(f"❌ Item test failed: {result.get('error', 'Unknown error')}")