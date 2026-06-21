# backend/services/scrapers/ajio_scraper.py
"""
Ajio.com Scraper - Extracts sneaker prices and availability
Uses Playwright for dynamic content
"""

import asyncio
import logging
import random
from typing import Dict, Optional
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

logger = logging.getLogger("AjioScraper")

# User agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]


async def scrape_ajio(brand: str, model: str, style_code: Optional[str] = None) -> Dict:
    """
    Scrape Ajio.com for sneaker prices

    Args:
        brand: Sneaker brand (e.g., "Nike", "Adidas")
        model: Sneaker model (e.g., "Air Force 1", "Ultraboost")
        style_code: Optional style code for more precise search

    Returns:
        Dict with keys: site, title, price, original_price, discount, availability, url, error
    """
    result = {
        "site": "Ajio.com",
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
        logger.info(f"🔍 Searching Ajio.com for: {search_query}")

        async with async_playwright() as p:
            # Launch browser in headless mode
            browser = await p.chromium.launch(headless=True)

            # Random user agent
            user_agent = random.choice(USER_AGENTS)
            context = await browser.new_context(user_agent=user_agent)
            page = await context.new_page()

            # Navigate to Ajio search
            base_url = "https://www.ajio.com"
            search_url = f"{base_url}/search/?text={search_query.replace(' ', '%20')}"

            await page.goto(search_url, wait_until="domcontentloaded", timeout=15000)

            # Polite delay (1-2 seconds)
            await asyncio.sleep(random.uniform(1.5, 2.5))

            # Wait for product items to load
            try:
                await page.wait_for_selector('.item', timeout=10000)
            except PlaywrightTimeout:
                logger.warning(f"⚠️ Ajio: No results found for {search_query}")
                result["error"] = "No results found"
                await browser.close()
                return result

            # Extract first product
            first_product = await page.query_selector('.item')

            if not first_product:
                result["error"] = "No products found"
                await browser.close()
                return result

            # Extract title (brand + product name)
            brand_elem = await first_product.query_selector('.brand')
            name_elem = await first_product.query_selector('.nameCls')

            if brand_elem and name_elem:
                brand_text = (await brand_elem.inner_text()).strip()
                name_text = (await name_elem.inner_text()).strip()
                result["title"] = f"{brand_text} {name_text}"
            elif name_elem:
                result["title"] = (await name_elem.inner_text()).strip()

            # Extract price (discounted price)
            price_elem = await first_product.query_selector('.price .price-value')
            if price_elem:
                price_text = await price_elem.inner_text()
                # Extract numeric value (e.g., "₹4,999" -> 4999)
                price_text = price_text.replace('₹', '').replace(',', '').strip()
                try:
                    result["price"] = float(price_text)
                except ValueError:
                    logger.warning(f"⚠️ Ajio: Could not parse price: {price_text}")

            # Extract original price (MRP)
            original_price_elem = await first_product.query_selector('.price .orginal-price')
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
                    logger.warning(f"⚠️ Ajio: Could not parse original price: {original_price_text}")

            # Extract discount percentage (alternative)
            if not result["discount"]:
                discount_elem = await first_product.query_selector('.discount')
                if discount_elem:
                    discount_text = await discount_elem.inner_text()
                    # Extract numeric value (e.g., "(40% off)" -> 40)
                    discount_text = discount_text.replace('(', '').replace('% off)', '').replace('%', '').strip()
                    try:
                        result["discount"] = float(discount_text)
                    except ValueError:
                        pass

            # Extract URL
            link_elem = await first_product.query_selector('a.rilrtl-products-list__link')
            if link_elem:
                href = await link_elem.get_attribute('href')
                if href:
                    result["url"] = f"{base_url}{href}" if href.startswith('/') else href

            # Check availability
            if result["price"]:
                result["availability"] = "In Stock"

            logger.info(f"✅ Ajio: Found {result['title'][:50]}... at ₹{result['price']}")

            await browser.close()

    except PlaywrightTimeout as e:
        logger.error(f"❌ Ajio: Timeout error - {e}")
        result["error"] = "Timeout"
    except Exception as e:
        logger.error(f"❌ Ajio: Scraping error - {e}")
        result["error"] = str(e)

    return result


async def test_ajio_scraper():
    """Test function for Ajio scraper"""
    print("\n=== Testing Ajio.com Scraper ===\n")

    # Test with Nike shoes
    result1 = await scrape_ajio("Nike", "Air Max")
    print(f"Test 1 - Nike Air Max:")
    print(f"  Title: {result1['title']}")
    print(f"  Price: ₹{result1['price']}")
    print(f"  Original Price: ₹{result1['original_price']}")
    print(f"  Discount: {result1['discount']}%")
    print(f"  Availability: {result1['availability']}")
    print(f"  URL: {result1['url'][:80]}..." if result1['url'] else None)
    print(f"  Error: {result1['error']}\n")

    # Test with Adidas shoes
    result2 = await scrape_ajio("Adidas", "Superstar")
    print(f"Test 2 - Adidas Superstar:")
    print(f"  Title: {result2['title']}")
    print(f"  Price: ₹{result2['price']}")
    print(f"  Availability: {result2['availability']}")
    print(f"  Error: {result2['error']}\n")


if __name__ == "__main__":
    # Run test
    asyncio.run(test_ajio_scraper())