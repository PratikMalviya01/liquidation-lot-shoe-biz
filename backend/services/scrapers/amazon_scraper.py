# backend/services/scrapers/amazon_scraper.py
"""
Amazon.in Scraper - Extracts sneaker prices and availability
Uses Playwright for JavaScript rendering
"""

import asyncio
import logging
import random
from typing import Dict, Optional
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

logger = logging.getLogger("AmazonScraper")

# User agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]


async def scrape_amazon(brand: str, model: str, style_code: Optional[str] = None) -> Dict:
    """
    Scrape Amazon.in for sneaker prices

    Args:
        brand: Sneaker brand (e.g., "Nike", "Adidas")
        model: Sneaker model (e.g., "Air Force 1", "Ultraboost")
        style_code: Optional style code for more precise search

    Returns:
        Dict with keys: site, title, price, original_price, discount, availability, url, error
    """
    result = {
        "site": "Amazon.in",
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
        if style_code:
            search_query = f"{brand} {model} {style_code} shoes"
        else:
            search_query = f"{brand} {model} sneakers"

        logger.info(f"🔍 Searching Amazon.in for: {search_query}")

        async with async_playwright() as p:
            # Launch browser in headless mode
            browser = await p.chromium.launch(headless=True)

            # Random user agent
            user_agent = random.choice(USER_AGENTS)
            context = await browser.new_context(user_agent=user_agent)
            page = await context.new_page()

            # Navigate to Amazon.in search
            base_url = "https://www.amazon.in"
            search_url = f"{base_url}/s?k={search_query.replace(' ', '+')}"

            await page.goto(search_url, wait_until="domcontentloaded", timeout=15000)

            # Polite delay (1-2 seconds)
            await asyncio.sleep(random.uniform(1.0, 2.0))

            # Wait for search results
            try:
                await page.wait_for_selector('[data-component-type="s-search-result"]', timeout=10000)
            except PlaywrightTimeout:
                logger.warning(f"⚠️ Amazon: No results found for {search_query}")
                result["error"] = "No results found"
                await browser.close()
                return result

            # Extract first product (most relevant)
            first_product = await page.query_selector('[data-component-type="s-search-result"]')

            if not first_product:
                result["error"] = "No products found"
                await browser.close()
                return result

            # Extract title
            title_elem = await first_product.query_selector('h2 a span')
            if title_elem:
                result["title"] = (await title_elem.inner_text()).strip()

            # Extract price (current price)
            price_elem = await first_product.query_selector('.a-price .a-offscreen')
            if price_elem:
                price_text = await price_elem.inner_text()
                # Extract numeric value (e.g., "₹4,999" -> 4999)
                price_text = price_text.replace('₹', '').replace(',', '').strip()
                try:
                    result["price"] = float(price_text)
                except ValueError:
                    logger.warning(f"⚠️ Amazon: Could not parse price: {price_text}")

            # Extract original price (if discounted)
            original_price_elem = await first_product.query_selector('.a-price[data-a-strike="true"] .a-offscreen')
            if original_price_elem:
                original_price_text = await original_price_elem.inner_text()
                original_price_text = original_price_text.replace('₹', '').replace(',', '').strip()
                try:
                    result["original_price"] = float(original_price_text)

                    # Calculate discount percentage
                    if result["price"] and result["original_price"]:
                        discount = ((result["original_price"] - result["price"]) / result["original_price"]) * 100
                        result["discount"] = round(discount, 1)
                except ValueError:
                    logger.warning(f"⚠️ Amazon: Could not parse original price: {original_price_text}")

            # Extract URL
            link_elem = await first_product.query_selector('h2 a')
            if link_elem:
                href = await link_elem.get_attribute('href')
                if href:
                    result["url"] = f"{base_url}{href}" if href.startswith('/') else href

            # Check availability
            if result["price"]:
                result["availability"] = "In Stock"

            logger.info(f"✅ Amazon: Found {result['title'][:50]}... at ₹{result['price']}")

            await browser.close()

    except PlaywrightTimeout as e:
        logger.error(f"❌ Amazon: Timeout error - {e}")
        result["error"] = "Timeout"
    except Exception as e:
        logger.error(f"❌ Amazon: Scraping error - {e}")
        result["error"] = str(e)

    return result


async def test_amazon_scraper():
    """Test function for Amazon scraper"""
    print("\n=== Testing Amazon.in Scraper ===\n")

    # Test with Nike Air Force 1
    result1 = await scrape_amazon("Nike", "Air Force 1", "DD1503-101")
    print(f"Test 1 - Nike Air Force 1:")
    print(f"  Title: {result1['title']}")
    print(f"  Price: ₹{result1['price']}")
    print(f"  Original Price: ₹{result1['original_price']}")
    print(f"  Discount: {result1['discount']}%")
    print(f"  Availability: {result1['availability']}")
    print(f"  URL: {result1['url'][:80]}...")
    print(f"  Error: {result1['error']}\n")

    # Test with Adidas Ultraboost
    result2 = await scrape_amazon("Adidas", "Ultraboost", "GY7657")
    print(f"Test 2 - Adidas Ultraboost:")
    print(f"  Title: {result2['title']}")
    print(f"  Price: ₹{result2['price']}")
    print(f"  Availability: {result2['availability']}")
    print(f"  Error: {result2['error']}\n")


if __name__ == "__main__":
    # Run test
    asyncio.run(test_amazon_scraper())