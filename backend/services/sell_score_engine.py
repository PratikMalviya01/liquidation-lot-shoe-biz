# backend/services/sell_score_engine.py
"""
Sell Score Calculation Engine
Predicts liquidation lot selling potential based on 4 factors
Formula: SS = 10 × (0.40×T + 0.30×M + 0.20×P + 0.10×A)
"""

import logging
from typing import Dict, List, Optional
from .city_data import get_brand_affinity, get_city_market_score, get_affordability_threshold

logger = logging.getLogger("SellScoreEngine")


def calculate_sell_score(
    trend_score: float,
    brand: str,
    city: str,
    live_prices: List[float],
    sites_found: int
) -> Dict:
    """
    Calculate sell score (0-10) for a sneaker in a specific city

    Formula: SS = 10 × (0.40×T + 0.30×M + 0.20×P + 0.10×A)

    Args:
        trend_score: Google Trends score (0-1)
        brand: Sneaker brand (e.g., "Nike")
        city: Target city (e.g., "Indore")
        live_prices: List of market prices
        sites_found: Number of sites with available prices

    Returns:
        Dict with sell_score, breakdown, and reasoning
    """
    logger.info(f"🧮 Calculating sell score for {brand} in {city}")

    # Factor 1: Trend Interest (T) - 40% weight
    # Already normalized 0-1 from Google Trends
    trend_interest = trend_score
    logger.info(f"  T (Trend): {trend_interest:.3f}")

    # Factor 2: City Market Affinity (M) - 30% weight
    # Combines brand affinity + city market score
    brand_affinity = get_brand_affinity(city, brand)
    market_score = get_city_market_score(city)
    city_market_affinity = (brand_affinity * 0.6 + market_score * 0.4)
    logger.info(f"  M (Market): {city_market_affinity:.3f} (brand={brand_affinity:.2f}, city={market_score:.2f})")

    # Factor 3: Price Availability (P) - 20% weight
    # Based on number of sites found (0-4 sites → 0-1 score)
    max_sites = 4
    price_availability = min(sites_found / max_sites, 1.0)
    logger.info(f"  P (Price Avail): {price_availability:.3f} ({sites_found}/{max_sites} sites)")

    # Factor 4: Affordability Index (A) - 10% weight
    # Compares min price to city's affordability threshold
    affordability_index = 0.5  # Default
    if live_prices and len(live_prices) > 0:
        min_price = min(live_prices)
        threshold = get_affordability_threshold(city)

        # Score: lower price = higher affordability
        if min_price <= threshold:
            affordability_index = 1.0  # Very affordable
        elif min_price <= threshold * 1.5:
            affordability_index = 0.7  # Affordable
        elif min_price <= threshold * 2.0:
            affordability_index = 0.5  # Moderately affordable
        elif min_price <= threshold * 3.0:
            affordability_index = 0.3  # Expensive
        else:
            affordability_index = 0.1  # Very expensive

        logger.info(f"  A (Affordability): {affordability_index:.3f} (₹{min_price:,.0f} vs ₹{threshold:,.0f} threshold)")
    else:
        logger.warning("  A (Affordability): No prices available, using default 0.5")

    # Calculate weighted sell score
    sell_score = 10 * (
        0.40 * trend_interest +
        0.30 * city_market_affinity +
        0.20 * price_availability +
        0.10 * affordability_index
    )

    # Round to 1 decimal
    sell_score = round(sell_score, 1)

    logger.info(f"✅ Sell Score: {sell_score}/10")

    # Generate recommendation
    recommendation, recommendation_badge = _generate_recommendation(sell_score)

    # Generate reasoning
    reasoning = _generate_reasoning(
        sell_score,
        trend_interest,
        city_market_affinity,
        price_availability,
        affordability_index,
        brand,
        city
    )

    return {
        "sell_score": sell_score,
        "breakdown": {
            "trend_interest": round(trend_interest, 3),
            "city_market_affinity": round(city_market_affinity, 3),
            "price_availability": round(price_availability, 3),
            "affordability_index": round(affordability_index, 3),
        },
        "weights": {
            "trend": "40%",
            "market": "30%",
            "price": "20%",
            "affordability": "10%"
        },
        "recommendation": recommendation,
        "recommendation_badge": recommendation_badge,
        "reasoning": reasoning,
        "city": city,
        "brand": brand,
    }


def _generate_recommendation(score: float) -> tuple[str, str]:
    """
    Generate recommendation based on sell score

    Args:
        score: Sell score 0-10

    Returns:
        Tuple of (recommendation text, badge label)
    """
    if score >= 8.5:
        return (
            "🔥 HOT SELLER! This sneaker will move fast in this market.",
            "HOT_SELLER"
        )
    elif score >= 7.0:
        return (
            "✅ STRONG BUY. Good selling potential with decent margins.",
            "STRONG_BUY"
        )
    elif score >= 5.5:
        return (
            "👍 GOOD BET. Should sell at moderate pace.",
            "GOOD_BET"
        )
    elif score >= 4.0:
        return (
            "⚠️ CAUTIOUS. Slower-moving inventory, price competitively.",
            "CAUTIOUS"
        )
    else:
        return (
            "❌ AVOID. Poor selling potential in this market.",
            "AVOID"
        )


def _generate_reasoning(
    score: float,
    trend: float,
    market: float,
    price: float,
    afford: float,
    brand: str,
    city: str
) -> str:
    """Generate detailed reasoning for the sell score"""

    reasons = []

    # Trend analysis
    if trend >= 0.7:
        reasons.append(f"Very high search demand for {brand}")
    elif trend >= 0.5:
        reasons.append(f"Strong search interest for {brand}")
    elif trend >= 0.3:
        reasons.append(f"Moderate search interest for {brand}")
    else:
        reasons.append(f"Low search demand for {brand}")

    # Market analysis
    if market >= 0.7:
        reasons.append(f"{city} is a strong market for this brand")
    elif market >= 0.5:
        reasons.append(f"{city} has moderate affinity for this brand")
    else:
        reasons.append(f"{city} has lower brand awareness")

    # Price availability
    if price >= 0.75:
        reasons.append("Widely available (easy to verify pricing)")
    elif price >= 0.5:
        reasons.append("Available on multiple platforms")
    else:
        reasons.append("Limited availability online")

    # Affordability
    if afford >= 0.7:
        reasons.append("Priced within local buying power")
    elif afford >= 0.5:
        reasons.append("Moderately priced for this market")
    else:
        reasons.append("Higher price point for this market")

    return ". ".join(reasons) + "."


def test_sell_score_engine():
    """Test function for sell score engine"""
    print("\n" + "="*60)
    print("Testing Sell Score Engine")
    print("="*60 + "\n")

    # Test Case 1: Nike Air Force 1 in Indore (should score high)
    print("Test 1: Nike Air Force 1 in Indore")
    print("-" * 60)
    result1 = calculate_sell_score(
        trend_score=0.75,  # High trend
        brand="Nike",
        city="Indore",
        live_prices=[4999, 5199, 4899, 5099],
        sites_found=4
    )
    print(f"  Sell Score: {result1['sell_score']}/10")
    print(f"  Breakdown:")
    for factor, value in result1['breakdown'].items():
        print(f"    {factor}: {value}")
    print(f"  Recommendation: {result1['recommendation_badge']}")
    print(f"  Reasoning: {result1['reasoning']}")
    print()

    # Test Case 2: Same sneaker in Dewas (should score lower)
    print("Test 2: Nike Air Force 1 in Dewas")
    print("-" * 60)
    result2 = calculate_sell_score(
        trend_score=0.75,
        brand="Nike",
        city="Dewas",
        live_prices=[4999, 5199, 4899, 5099],
        sites_found=4
    )
    print(f"  Sell Score: {result2['sell_score']}/10")
    print(f"  Recommendation: {result2['recommendation_badge']}")
    print(f"  Reasoning: {result2['reasoning']}")
    print()

    # Test Case 3: Low-demand sneaker in any city (should score low)
    print("Test 3: Unknown Brand in Rau (Low Score)")
    print("-" * 60)
    result3 = calculate_sell_score(
        trend_score=0.2,  # Low trend
        brand="Generic",
        city="Rau",
        live_prices=[12999, 13999],
        sites_found=2
    )
    print(f"  Sell Score: {result3['sell_score']}/10")
    print(f"  Recommendation: {result3['recommendation_badge']}")
    print(f"  Reasoning: {result3['reasoning']}")
    print()

    # Test Case 4: Compare all 5 cities with same sneaker
    print("Test 4: Adidas Ultraboost across all cities")
    print("-" * 60)
    cities = ["Indore", "Bhopal", "Rau", "Mhow", "Dewas"]
    for city in cities:
        result = calculate_sell_score(
            trend_score=0.65,
            brand="Adidas",
            city=city,
            live_prices=[6999, 7499, 6799],
            sites_found=3
        )
        print(f"  {city:15} → {result['sell_score']}/10 ({result['recommendation_badge']})")

    print()
    print("="*60)


if __name__ == "__main__":
    test_sell_score_engine()