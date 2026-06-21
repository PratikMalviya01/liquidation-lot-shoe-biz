# backend/services/trend_analyzer.py
"""
Google Trends Analyzer
Fetches and analyzes sneaker search trends using PyTrends (FREE)
"""

import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import time

logger = logging.getLogger("TrendAnalyzer")

# Global PyTrends instance (initialized once)
_pytrends = None


def initialize_pytrends():
    """
    Initialize PyTrends client
    Configured for Indian market
    """
    global _pytrends

    if _pytrends is not None:
        return

    try:
        from pytrends.request import TrendReq

        # Initialize for Indian region
        # hl = language, tz = timezone offset (IST = UTC+5:30 = 330 minutes)
        _pytrends = TrendReq(
            hl='en-IN',
            tz=330,
            timeout=(10, 25),  # (connect, read) timeouts
            retries=2,
            backoff_factor=0.5
        )

        logger.info("✅ PyTrends initialized for Indian market")

    except Exception as e:
        logger.error(f"❌ Failed to initialize PyTrends: {e}")
        raise


def get_trend_data(
    keywords: List[str],
    timeframe: str = 'today 3-m',  # Last 3 months
    geo: str = 'IN'  # India
) -> Dict:
    """
    Fetch Google Trends data for keywords

    Args:
        keywords: List of search keywords (max 5)
        timeframe: Time period ('today 1-m', 'today 3-m', 'today 12-m')
        geo: Geographic location code ('IN' for India)

    Returns:
        Dict with trend data and normalized score
    """
    if not keywords or len(keywords) == 0:
        return {
            "error": "No keywords provided",
            "trend_score": 0.0,
            "description": "No data"
        }

    # Ensure PyTrends is initialized
    if _pytrends is None:
        initialize_pytrends()

    try:
        logger.info(f"📈 Fetching trends for: {keywords}")

        # Build payload (search terms)
        _pytrends.build_payload(
            kw_list=keywords[:5],  # Max 5 keywords
            cat=0,  # All categories
            timeframe=timeframe,
            geo=geo,
            gprop=''  # Web search (not YouTube, News, etc.)
        )

        # Get interest over time (returns pandas DataFrame)
        interest_over_time = _pytrends.interest_over_time()

        if interest_over_time.empty:
            logger.warning(f"⚠️ No trend data found for {keywords}")
            return {
                "error": "No trend data available",
                "trend_score": 0.0,
                "description": "No search interest found",
                "keywords": keywords
            }

        # Calculate normalized score (0-1)
        # Use last 30 days average (not just current value)
        last_30_days = interest_over_time.tail(30)

        # Average across all keywords (exclude 'isPartial' column)
        avg_scores = {}
        for keyword in keywords:
            if keyword in last_30_days.columns:
                avg_scores[keyword] = last_30_days[keyword].mean()

        # Overall average (normalized to 0-1)
        overall_avg = sum(avg_scores.values()) / len(avg_scores) if avg_scores else 0
        normalized_score = overall_avg / 100.0  # Google Trends scores are 0-100

        # Generate description
        description = _generate_trend_description(normalized_score, avg_scores)

        # Get recent trend (increasing/decreasing/stable)
        recent_trend = _analyze_trend_direction(interest_over_time, keywords)

        logger.info(f"✅ Trend score: {normalized_score:.3f} ({description})")

        return {
            "trend_score": round(normalized_score, 3),
            "description": description,
            "keywords": keywords,
            "avg_scores": {k: round(v, 1) for k, v in avg_scores.items()},
            "recent_trend": recent_trend,
            "timeframe": timeframe,
            "geo": geo,
            "success": True
        }

    except Exception as e:
        logger.error(f"❌ Trend fetch failed: {e}")

        # Return default values on error
        return {
            "error": str(e),
            "trend_score": 0.5,  # Default medium score
            "description": "Unable to fetch trend data",
            "keywords": keywords,
            "success": False
        }


def get_sneaker_trends(brand: str, model: str) -> Dict:
    """
    Get trend data specifically for a sneaker

    Args:
        brand: Sneaker brand (e.g., "Nike")
        model: Sneaker model (e.g., "Air Force 1")

    Returns:
        Trend data dict
    """
    # Build search keywords (multiple variants for better data)
    keywords = []

    # Primary keywords
    keywords.append(f"{brand} {model}")
    keywords.append(f"{brand} {model} shoes")

    # Add brand-only if space (max 5 keywords)
    if len(keywords) < 5:
        keywords.append(brand)

    # Fetch trends
    return get_trend_data(keywords, timeframe='today 3-m', geo='IN')


def _generate_trend_description(score: float, keyword_scores: Dict[str, float]) -> str:
    """
    Generate human-readable trend description

    Args:
        score: Normalized score 0-1
        keyword_scores: Individual keyword scores

    Returns:
        Description string
    """
    if score >= 0.7:
        return "Very high search interest"
    elif score >= 0.5:
        return "High search interest"
    elif score >= 0.3:
        return "Moderate search interest"
    elif score >= 0.1:
        return "Low search interest"
    else:
        return "Very low search interest"


def _analyze_trend_direction(df, keywords: List[str]) -> str:
    """
    Analyze if trend is increasing, decreasing, or stable

    Args:
        df: Pandas DataFrame with trend data
        keywords: List of keywords

    Returns:
        "increasing", "decreasing", or "stable"
    """
    try:
        # Compare last 7 days vs previous 7 days
        last_7 = df.tail(7)
        previous_7 = df.tail(14).head(7)

        # Average across keywords
        last_avg = 0
        prev_avg = 0
        count = 0

        for keyword in keywords:
            if keyword in last_7.columns:
                last_avg += last_7[keyword].mean()
                prev_avg += previous_7[keyword].mean()
                count += 1

        if count == 0:
            return "stable"

        last_avg /= count
        prev_avg /= count

        # Calculate change
        change = (last_avg - prev_avg) / (prev_avg + 1)  # +1 to avoid div by zero

        if change > 0.15:  # 15% increase
            return "increasing"
        elif change < -0.15:  # 15% decrease
            return "decreasing"
        else:
            return "stable"

    except Exception:
        return "stable"


async def get_cached_trends(brand: str, model: str) -> Dict:
    """
    Get trend data with Redis caching (12-hour TTL)

    Args:
        brand: Sneaker brand
        model: Sneaker model

    Returns:
        Trend data dict
    """
    from .cache_manager import get_cached_prices, set_cached_prices

    # Generate cache key
    cache_key = f"trends:{brand.lower().replace(' ', '_')}_{model.lower().replace(' ', '_')}"

    # Check cache first
    cached = get_cached_prices(cache_key)
    if cached:
        logger.info(f"✅ Using cached trend data for {brand} {model}")
        cached['cache_hit'] = True
        return cached

    # Fetch fresh data
    logger.info(f"🔄 Fetching fresh trend data for {brand} {model}")
    trend_data = get_sneaker_trends(brand, model)

    # Cache for 12 hours
    if trend_data.get('success'):
        set_cached_prices(cache_key, trend_data, ttl_hours=12)

    trend_data['cache_hit'] = False
    return trend_data


async def test_trend_analyzer():
    """Test function for trend analyzer"""
    print("\n" + "="*60)
    print("Testing Google Trends Analyzer")
    print("="*60 + "\n")

    # Test 1: Nike Air Force 1
    print("Test 1: Nike Air Force 1")
    print("-" * 60)
    result1 = await get_cached_trends("Nike", "Air Force 1")
    print(f"  Trend Score: {result1['trend_score']}")
    print(f"  Description: {result1['description']}")
    print(f"  Recent Trend: {result1.get('recent_trend', 'N/A')}")
    print(f"  Keywords: {result1['keywords']}")
    print(f"  Avg Scores: {result1.get('avg_scores', {})}")
    print(f"  Cache Hit: {result1.get('cache_hit', False)}")
    print(f"  Success: {result1.get('success', False)}")
    if 'error' in result1:
        print(f"  Error: {result1['error']}")
    print()

    # Small delay to respect rate limits
    time.sleep(2)

    # Test 2: Adidas Ultraboost
    print("Test 2: Adidas Ultraboost")
    print("-" * 60)
    result2 = await get_cached_trends("Adidas", "Ultraboost")
    print(f"  Trend Score: {result2['trend_score']}")
    print(f"  Description: {result2['description']}")
    print(f"  Recent Trend: {result2.get('recent_trend', 'N/A')}")
    print(f"  Success: {result2.get('success', False)}")
    print()

    # Test 3: Cache hit (re-fetch Test 1)
    print("Test 3: Cache Hit Test (Nike Air Force 1)")
    print("-" * 60)
    result3 = await get_cached_trends("Nike", "Air Force 1")
    print(f"  Trend Score: {result3['trend_score']}")
    print(f"  Cache Hit: {result3.get('cache_hit', False)} (should be True)")
    print()

    print("="*60)


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_trend_analyzer())