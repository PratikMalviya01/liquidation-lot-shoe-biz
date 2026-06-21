# backend/services/scrapers/flipkart_scraper.py
"""
Flipkart.com Scraper - Extracts sneaker prices and availability
Uses BeautifulSoup4 for simpler HTML structure
"""

import asyncio
import logging
import random
import requests
from typing import Dict, Optional
from bs4 import BeautifulSoup
import time

logger = logging.getLogger("FlipkartScraper")

# User agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]


async def scrape_flipkart(brand: str, model: str, style_code: Optional[str] = None) -> Dict:
    """
    Scrape Flipkart.com for sneaker prices

    Args:
        brand: Sneaker brand (e.g., "Nike", "Adidas")
        model: Sneaker model (e.g., "Air Force 1", "Ultraboost")
        style_code: Optional style code for more precise search

    Returns:
        Dict with keys: site, title, price, original_price, discount, availability, url, error
    """
    result = {
        "site": "Flipkart.com",
        "title": None,
        "price": None,
        "original_price": None,
        "discount": None,
        "availability": "Out of Stock",
        "url": None,
        "error": None
    }

    try:
        # Build search query
        search_query = f"{brand} {model} shoes"
        logger.info(f"🔍 Searching Flipkart.com for: {search_query}")

        # Prepare headers
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }

        # Build search URL
        base_url = "https://www.flipkart.com"
        search_url = f"{base_url}/search?q={search_query.replace(' ', '+')}"

        # Polite delay before request
        await asyncio.sleep(random.uniform(1.0, 2.0))

        # Make request
        response = requests.get(search_url, headers=headers, timeout=15)

        if response.status_code != 200:
            logger.warning(f"⚠️ Flipkart: HTTP {response.status_code}")
            result["error"] = f"HTTP {response.status_code}"
            return result

        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')

        # Find product cards (Flipkart uses various class names)
        # Try multiple selectors
        product = None
        selectors = [
            '[data-id]',  # Product card with data-id
            '._1AtVbE',   # Common product card class
            '._13oc-S',   # Alternative product card class
        ]

        for selector in selectors:
            products = soup.select(selector)
            if products:
                # Filter for products (exclude ads)
                for p in products:
                    # Check if it's an actual product (has title and price)
                    title_elem = p.select_one('a.IRpwTa, a.s1Q9rs, ._4rR01T')
                    price_elem = p.select_one('._30jeq3, ._1_Item')
                    if title_elem and price_elem:
                        product = p
                        break
                if product:
                    break

        if not product:
            logger.warning(f"⚠️ Flipkart: No products found for {search_query}")
            result["error"] = "No products found"
            return result

        # Extract title
        title_elem = product.select_one('a.IRpwTa, a.s1Q9rs, ._4rR01T, .KzDlHZ')
        if title_elem:
            result["title"] = title_elem.text.strip()

        # Extract price (current price)
        price_elem = product.select_one('._30jeq3, ._1_Item, ._3tbKJL')
        if price_elem:
            price_text = price_elem.text.strip()
            # Extract numeric value (e.g., "₹4,999" -> 4999)
            price_text = price_text.replace('₹', '').replace(',', '').strip()
            try:
                result["price"] = float(price_text)
            except ValueError:
                logger.warning(f"⚠️ Flipkart: Could not parse price: {price_text}")

        # Extract original price (if discounted)
        original_price_elem = product.select_one('._3I9_wc, ._2_R_DZ')
        if original_price_elem:
            original_price_text = original_price_elem.text.strip()
            original_price_text = original_price_text.replace('₹', '').replace(',', '').strip()
            try:
                result["original_price"] = float(original_price_text)

                # Calculate discount percentage
                if result["price"] and result["original_price"]:
                    discount = ((result["original_price"] - result["price"]) / result["original_price"]) * 100
                    result["discount"] = round(discount, 1)
            except ValueError:
                logger.warning(f"⚠️ Flipkart: Could not parse original price: {original_price_text}")

        # Extract discount percentage (alternative)
        if not result["discount"]:
            discount_elem = product.select_one('._3Ay6Sb')
            if discount_elem:
                discount_text = discount_elem.text.strip()
                # Extract numeric value (e.g., "40% off" -> 40)
                discount_text = discount_text.replace('% off', '').replace('%', '').strip()
                try:
                    result["discount"] = float(discount_text)
                except ValueError:
                    pass

        # Extract URL
        link_elem = product.select_one('a.IRpwTa, a.s1Q9rs, a._1fQZEK, a._2rpwqI')
        if link_elem:
            href = link_elem.get('href', '')
            if href:
                result["url"] = f"{base_url}{href}" if href.startswith('/') else href

        # Check availability
        if result["price"]:
            result["availability"] = "In Stock"

        logger.info(f"✅ Flipkart: Found {result['title'][:50]}... at ₹{result['price']}")

    except requests.RequestException as e:
        logger.error(f"❌ Flipkart: Request error - {e}")
        result["error"] = "Request failed"
    except Exception as e:
        logger.error(f"❌ Flipkart: Scraping error - {e}")
        result["error"] = str(e)

    return result


async def test_flipkart_scraper():
    """Test function for Flipkart scraper"""
    print("\n=== Testing Flipkart.com Scraper ===\n")

    # Test with Nike shoes
    result1 = await scrape_flipkart("Nike", "Air Max")
    print(f"Test 1 - Nike Air Max:")
    print(f"  Title: {result1['title']}")
    print(f"  Price: ₹{result1['price']}")
    print(f"  Original Price: ₹{result1['original_price']}")
    print(f"  Discount: {result1['discount']}%")
    print(f"  Availability: {result1['availability']}")
    print(f"  URL: {result1['url'][:80]}..." if result1['url'] else None)
    print(f"  Error: {result1['error']}\n")

    # Test with Adidas shoes
    result2 = await scrape_flipkart("Adidas", "Ultraboost")
    print(f"Test 2 - Adidas Ultraboost:")
    print(f"  Title: {result2['title']}")
    print(f"  Price: ₹{result2['price']}")
    print(f"  Availability: {result2['availability']}")
    print(f"  Error: {result2['error']}\n")


if __name__ == "__main__":
    # Run test
    asyncio.run(test_flipkart_scraper())