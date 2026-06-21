# backend/services/price_scraper.py
"""
Unified Price Scraping Service
Orchestrates parallel scraping across all 4 e-commerce sites
"""

import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime

from .scrapers.amazon_scraper import scrape_amazon
from .scrapers.myntra_scraper import scrape_myntra
from .scrapers.flipkart_scraper import scrape_flipkart
from .scrapers.ajio_scraper import scrape_ajio

logger = logging.getLogger("PriceScraper")


async def scrape_all_prices(brand: str, model: str, style_code: Optional[str] = None) -> Dict:
    """
    Scrape prices from all 4 sites in parallel

    Args:
        brand: Sneaker brand (e.g., "Nike", "Adidas")
        model: Sneaker model (e.g., "Air Force 1", "Ultraboost")
        style_code: Optional style code for more precise search

    Returns:
        Dict with:
            - sites: List of price data from each site
            - summary: Aggregated statistics (min, max, avg prices)
            - metadata: Scraping metadata (timestamp, success rate)
    """
    logger.info(f"🚀 Starting parallel price scraping for {brand} {model}")
    start_time = datetime.now()

    # Run all scrapers in parallel using asyncio.gather
    # gather() will NOT raise on individual scraper failures
    results = await asyncio.gather(
        scrape_amazon(brand, model, style_code),
        scrape_myntra(brand, model, style_code),
        scrape_flipkart(brand, model, style_code),
        scrape_ajio(brand, model, style_code),
        return_exceptions=True  # Don't fail entire operation on individual errors
    )

    # Process results
    sites_data = []
    valid_prices = []

    for result in results:
        # Handle exceptions
        if isinstance(result, Exception):
            logger.error(f"❌ Scraper failed with exception: {result}")
            continue

        # Add to sites data
        sites_data.append(result)

        # Collect valid prices for statistics
        if result.get("price") and not result.get("error"):
            valid_prices.append(result["price"])

    # Calculate summary statistics
    summary = {
        "min_price": min(valid_prices) if valid_prices else None,
        "max_price": max(valid_prices) if valid_prices else None,
        "avg_price": round(sum(valid_prices) / len(valid_prices), 2) if valid_prices else None,
        "price_range": max(valid_prices) - min(valid_prices) if len(valid_prices) >= 2 else None,
        "total_sites": len(sites_data),
        "successful_sites": len(valid_prices),
        "success_rate": round((len(valid_prices) / len(sites_data)) * 100, 1) if sites_data else 0,
    }

    # Calculate elapsed time
    elapsed_time = (datetime.now() - start_time).total_seconds()

    # Metadata
    metadata = {
        "timestamp": datetime.now().isoformat(),
        "elapsed_seconds": round(elapsed_time, 2),
        "brand": brand,
        "model": model,
        "style_code": style_code,
    }

    logger.info(f"✅ Price scraping completed in {elapsed_time:.2f}s")
    logger.info(f"📊 Success rate: {summary['success_rate']}% ({summary['successful_sites']}/{summary['total_sites']} sites)")
    if summary['min_price']:
        logger.info(f"💰 Price range: ₹{summary['min_price']} - ₹{summary['max_price']}")

    return {
        "sites": sites_data,
        "summary": summary,
        "metadata": metadata,
    }


async def get_best_deal(brand: str, model: str, style_code: Optional[str] = None) -> Optional[Dict]:
    """
    Get the best deal (lowest price) from all sites

    Args:
        brand: Sneaker brand
        model: Sneaker model
        style_code: Optional style code

    Returns:
        Dict with best deal info, or None if no prices found
    """
    results = await scrape_all_prices(brand, model, style_code)

    # Filter for valid prices
    valid_deals = [
        site for site in results["sites"]
        if site.get("price") and not site.get("error")
    ]

    if not valid_deals:
        return None

    # Sort by price (ascending)
    valid_deals.sort(key=lambda x: x["price"])

    # Return best deal (lowest price)
    best_deal = valid_deals[0]

    logger.info(f"🏆 Best deal: {best_deal['site']} at ₹{best_deal['price']}")

    return best_deal


async def get_price_comparison(brand: str, model: str, style_code: Optional[str] = None) -> List[Dict]:
    """
    Get sorted price comparison (lowest to highest)

    Args:
        brand: Sneaker brand
        model: Sneaker model
        style_code: Optional style code

    Returns:
        List of site data sorted by price (lowest first)
    """
    results = await scrape_all_prices(brand, model, style_code)

    # Filter for valid prices
    valid_deals = [
        site for site in results["sites"]
        if site.get("price") and not site.get("error")
    ]

    # Sort by price (ascending)
    valid_deals.sort(key=lambda x: x["price"])

    return valid_deals


async def test_price_scraper():
    """Test function for unified price scraper"""
    print("\n" + "="*60)
    print("Testing Unified Price Scraper")
    print("="*60 + "\n")

    # Test with Nike Air Force 1
    print("Test 1: Nike Air Force 1")
    print("-" * 60)
    results = await scrape_all_prices("Nike", "Air Force 1", "DD1503-101")

    print(f"\n📊 Summary Statistics:")
    print(f"  Min Price: ₹{results['summary']['min_price']}")
    print(f"  Max Price: ₹{results['summary']['max_price']}")
    print(f"  Avg Price: ₹{results['summary']['avg_price']}")
    print(f"  Success Rate: {results['summary']['success_rate']}%")
    print(f"  Time Taken: {results['metadata']['elapsed_seconds']}s")

    print(f"\n🛒 Site Results:")
    for site in results['sites']:
        status = "✅" if site['price'] and not site['error'] else "❌"
        print(f"  {status} {site['site']}: ₹{site['price']} ({site['availability']})")
        if site['error']:
            print(f"     Error: {site['error']}")

    # Test best deal
    print("\n" + "="*60)
    print("Test 2: Get Best Deal")
    print("-" * 60)
    best_deal = await get_best_deal("Adidas", "Ultraboost")
    if best_deal:
        print(f"🏆 Best Deal: {best_deal['site']}")
        print(f"   Price: ₹{best_deal['price']}")
        print(f"   Title: {best_deal['title']}")
        print(f"   Discount: {best_deal['discount']}%")

    print("\n" + "="*60)


if __name__ == "__main__":
    # Run tests
    asyncio.run(test_price_scraper())