\# eBay to TikTok Shop Normalizer



A Django application that fetches product data from eBay's Browse API and normalizes it for TikTok Shop's Create Product API.



\## Features



\- 🔍 \*\*Product Lookup\*\*: Fetch single product details from eBay

\- 🏪 \*\*Store Products\*\*: Get all products from an eBay store with pagination

\- 🔎 \*\*Search\*\*: Search eBay products by keyword

\- 🔄 \*\*TikTok Normalization\*\*: Transform eBay product data to TikTok Shop format

\- 📦 \*\*Full Pagination\*\*: Get ALL products from a store (not just 50)

\- 🌍 \*\*Multi-Marketplace\*\*: Auto-detects and switches between eBay marketplaces

\- ⚡ \*\*Fast \& Cached\*\*: Uses Django caching for performance



\## Tech Stack



\- Python 3.14+

\- Django 4.2

\- eBay Browse API (OAuth 2.0)

\- Requests Library

\- SQLite (default)



\## Installation



\### 1. Clone the Repository



```bash

git clone https://github.com/yourusername/ebay-tiktok-normalizer.git

cd ebay-tiktok-normalizer

