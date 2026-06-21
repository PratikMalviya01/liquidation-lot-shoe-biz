# backend/services/scrapers/myntra_scraper.py
"""
Myntra.com Scraper - Extracts sneaker prices and availability
Uses Playwright for JavaScript-heavy pages
"""

import asyncio
import logging
import random
from typing import Dict, Optional
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

logger = logging.getLogger("MyntraScraper")

# User agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]


async def scrape_myntra(brand: str, model: str, style_code: Optional[str] = None) -> Dict:
    """
    Scrape Myntra.com for sneaker prices

    Args:
        brand: Sneaker brand (e.g., "Nike", "Adidas")
        model: Sneaker model (e.g., "Air Force 1", "Ultraboost")
        style_code: Optional style code for more precise search

    Returns:
        Dict with keys: site, title, price, original_price, discount, availability, url, error
    """
    result = {
        "site": "Myntra.com",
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
        logger.info(f"🔍 Searching Myntra.com for: {search_query}")

        async with async_playwright() as p:
            # Launch browser in headless mode
            browser = await p.chromium.launch(headless=True)

            # Random user agent
            user_agent = random.choice(USER_AGENTS)
            context = await browser.new_context(user_agent=user_agent)
            page = await context.new_page()

            # Navigate to Myntra search
            base_url = "https://www.myntra.com"
            search_url = f"{base_url}/{brand.lower()}-{model.lower().replace(' ', '-')}"

            # Try direct category URL first, fallback to search
            try:
                await page.goto(search_url, wait_until="domcontentloaded", timeout=15000)
            except:
                # Fallback to search page
                search_url = f"{base_url}/search?q={search_query.replace(' ', '%20')}"
                await page.goto(search_url, wait_until="domcontentloaded", timeout=15000)

            # Polite delay (1-2 seconds)
            await asyncio.sleep(random.uniform(1.0, 2.0))

            # Wait for product cards to load (Myntra uses React)
            try:
                await page.wait_for_selector('.product-base', timeout=10000)
            except PlaywrightTimeout:
                logger.warning(f"⚠️ Myntra: No results found for {search_query}")
                result["error"] = "No results found"
                await browser.close()
                return result

            # Extract first product
            first_product = await page.query_selector('.product-base')

            if not first_product:
                result["error"] = "No products found"
                await browser.close()
                return result

            # Extract title (brand + product name)
            brand_elem = await first_product.query_selector('.product-brand')
            product_elem = await first_product.query_selector('.product-product')

            if brand_elem and product_elem:
                brand_text = (await brand_elem.inner_text()).strip()
                product_text = (await product_elem.inner_text()).strip()
                result["title"] = f"{brand_text} {product_text}"

            # Extract price (discounted price)
            price_elem = await first_product.query_selector('.product-discountedPrice')
            if price_elem:
                price_text = await price_elem.inner_text()
                # Extract numeric value (e.g., "Rs. 4999" -> 4999)
                price_text = price_text.replace('Rs.', '').replace(',', '').strip()
                try:
                    result["price"] = float(price_text)
                except ValueError:
                    logger.warning(f"⚠️ Myntra: Could not parse price: {price_text}")

            # Extract original price (MRP)
            original_price_elem = await first_product.query_selector('.product-strike')
            if original_price_elem:
                original_price_text = await original_price_elem.inner_text()
                original_price_text = original_price_text.replace('Rs.', '').replace(',', '').strip()
                try:
                    result["original_price"] = float(original_price_text)
                except ValueError:
                    logger.warning(f"⚠️ Myntra: Could not parse original price: {original_price_text}")

            # Extract discount percentage
            discount_elem = await first_product.query_selector('.product-discountPercentage')
            if discount_elem:
                discount_text = await discount_elem.inner_text()
                # Extract numeric value (e.g., "(40% OFF)" -> 40)
                discount_text = discount_text.replace('(', '').replace('% OFF)', '').strip()
                try:
                    result["discount"] = float(discount_text)
                except ValueError:
                    logger.warning(f"⚠️ Myntra: Could not parse discount: {discount_text}")

            # Extract URL
            link_elem = await first_product.query_selector('a')
            if link_elem:
                href = await link_elem.get_attribute('href')
                if href:
                    result["url"] = f"{base_url}/{href}" if not href.startswith('http') else href

            # Check availability
            if result["price"]:
                result["availability"] = "In Stock"

            logger.info(f"✅ Myntra: Found {result['title'][:50]}... at ₹{result['price']}")

            await browser.close()

    except PlaywrightTimeout as e:
        logger.error(f"❌ Myntra: Timeout error - {e}")
        result["error"] = "Timeout"
    except Exception as e:
        logger.error(f"❌ Myntra: Scraping error - {e}")
        result["error"] = str(e)

    return result


async def test_myntra_scraper():
    """Test function for Myntra scraper"""
    print("\n=== Testing Myntra.com Scraper ===\n")

    # Test with Nike shoes
    result1 = await scrape_myntra("Nike", "Air Max")
    print(f"Test 1 - Nike Air Max:")
    print(f"  Title: {result1['title']}")
    print(f"  Price: ₹{result1['price']}")
    print(f"  Original Price: ₹{result1['original_price']}")
    print(f"  Discount: {result1['discount']}%")
    print(f"  Availability: {result1['availability']}")
    print(f"  URL: {result1['url'][:80]}..." if result1['url'] else None)
    print(f"  Error: {result1['error']}\n")

    # Test with Adidas shoes
    result2 = await scrape_myntra("Adidas", "Superstar")
    print(f"Test 2 - Adidas Superstar:")
    print(f"  Title: {result2['title']}")
    print(f"  Price: ₹{result2['price']}")
    print(f"  Availability: {result2['availability']}")
    print(f"  Error: {result2['error']}\n")


if __name__ == "__main__":
    # Run test
    asyncio.run(test_myntra_scraper())