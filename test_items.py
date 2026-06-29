import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ebay_tiktok_normalizer.settings')
sys.path.append('.')
django.setup()

from normalizer.ebay_api import eBayAPIClient

client = eBayAPIClient()

test_items = [
    '127803273701',
    '389432362717',
    '168343744552',
]

for item_id in test_items:
    print(f'\n{"="*50}')
    print(f'Testing: {item_id}')
    print('='*50)
    
    try:
        data = client.get_item(item_id)
        print('✅ SUCCESS!')
        print(f'  Title: {data.get("title", "N/A")[:60]}...')
        print(f'  Price: {data.get("price", {}).get("value", "N/A")}')
        print(f'  Seller: {data.get("seller", {}).get("username", "N/A")}')
    except Exception as e:
        print(f'❌ Error: {str(e)}')