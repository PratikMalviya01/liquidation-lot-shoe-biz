# backend/services/pricing_engine.py
"""
Cost Price Suggestion Engine
Calculates recommended liquidation purchase prices based on live market data
"""

import logging
from typing import Dict, List, Optional, Tuple
from enum import Enum

logger = logging.getLogger("PricingEngine")


class Recommendation(str, Enum):
    """Buy recommendation levels"""
    STRONG_BUY = "STRONG_BUY"      # Great deal, high margin potential
    BUY = "BUY"                      # Good deal, decent margin
    CAUTIOUS = "CAUTIOUS"            # Okay deal, thin margins
    DONT_BUY = "DONT_BUY"            # Poor deal, likely loss


class RecommendationColor(str, Enum):
    """Color codes for UI"""
    GREEN = "green"      # Strong Buy / Buy
    YELLOW = "yellow"    # Cautious
    RED = "red"          # Don't Buy


def calculate_cost_price(
    live_prices: List[float],
    target_margin_min: float = 0.30,  # 30% minimum margin
    target_margin_max: float = 0.50,  # 50% ideal margin
) -> Dict:
    """
    Calculate suggested cost price range for liquidation purchase

    Args:
        live_prices: List of current market prices from various sites
        target_margin_min: Minimum target margin (default 30%)
        target_margin_max: Maximum target margin (default 50%)

    Returns:
        Dict with:
            - suggested_lower: Lower bound of cost price (50% of min)
            - suggested_upper: Upper bound of cost price (70% of min)
            - min_market_price: Lowest market price found
            - max_market_price: Highest market price found
            - avg_market_price: Average market price
            - expected_margin_at_lower: Margin % if bought at lower bound
            - expected_margin_at_upper: Margin % if bought at upper bound
            - recommendation: Buy recommendation (STRONG_BUY/BUY/CAUTIOUS/DONT_BUY)
            - recommendation_color: Color code for UI (green/yellow/red)
            - reasoning: Explanation of recommendation
    """
    if not live_prices:
        logger.warning("⚠️ No live prices provided for cost calculation")
        return {
            "error": "No market prices available",
            "recommendation": Recommendation.DONT_BUY,
            "recommendation_color": RecommendationColor.RED,
            "reasoning": "Cannot calculate cost without market data"
        }

    # Calculate market statistics
    min_price = min(live_prices)
    max_price = max(live_prices)
    avg_price = sum(live_prices) / len(live_prices)

    logger.info(f"📊 Market analysis: Min=₹{min_price}, Max=₹{max_price}, Avg=₹{avg_price:.2f}")

    # Calculate suggested cost price range
    # Lower bound: 50% of minimum market price (aggressive, 50% margin)
    suggested_lower = min_price * 0.50

    # Upper bound: 70% of minimum market price (conservative, 30% margin)
    suggested_upper = min_price * 0.70

    # Calculate expected margins
    # Margin = (Sell Price - Cost Price) / Sell Price
    margin_at_lower = ((min_price - suggested_lower) / min_price) * 100
    margin_at_upper = ((min_price - suggested_upper) / min_price) * 100

    # Generate recommendation
    recommendation, color, reasoning = _generate_recommendation(
        min_price, max_price, avg_price, margin_at_lower, margin_at_upper
    )

    logger.info(f"💰 Suggested cost: ₹{suggested_lower:.0f} - ₹{suggested_upper:.0f}")
    logger.info(f"📈 Expected margin: {margin_at_upper:.1f}% - {margin_at_lower:.1f}%")
    logger.info(f"✅ Recommendation: {recommendation.value} ({color.value})")

    return {
        "suggested_lower": round(suggested_lower, 2),
        "suggested_upper": round(suggested_upper, 2),
        "suggested_range": f"₹{round(suggested_lower):,} - ₹{round(suggested_upper):,}",
        "min_market_price": round(min_price, 2),
        "max_market_price": round(max_price, 2),
        "avg_market_price": round(avg_price, 2),
        "price_spread": round(max_price - min_price, 2),
        "price_spread_percent": round(((max_price - min_price) / min_price) * 100, 1),
        "expected_margin_at_lower": round(margin_at_lower, 1),
        "expected_margin_at_upper": round(margin_at_upper, 1),
        "margin_range": f"{round(margin_at_upper, 1)}% - {round(margin_at_lower, 1)}%",
        "recommendation": recommendation.value,
        "recommendation_color": color.value,
        "reasoning": reasoning,
        "total_sites_compared": len(live_prices),
    }


def _generate_recommendation(
    min_price: float,
    max_price: float,
    avg_price: float,
    margin_at_lower: float,
    margin_at_upper: float
) -> Tuple[Recommendation, RecommendationColor, str]:
    """
    Generate buy recommendation based on market analysis

    Returns:
        Tuple of (recommendation, color, reasoning)
    """
    # Calculate price volatility
    price_spread_percent = ((max_price - min_price) / min_price) * 100

    # STRONG_BUY: High margins + stable prices
    if margin_at_upper >= 35 and price_spread_percent < 20:
        return (
            Recommendation.STRONG_BUY,
            RecommendationColor.GREEN,
            f"Strong buy: {margin_at_upper:.0f}%-{margin_at_lower:.0f}% margins with stable pricing (±{price_spread_percent:.0f}%). "
            f"Low risk, high profit potential."
        )

    # BUY: Good margins OR high margins with some volatility
    if margin_at_upper >= 30 or (margin_at_upper >= 25 and price_spread_percent < 30):
        return (
            Recommendation.BUY,
            RecommendationColor.GREEN,
            f"Good buy: {margin_at_upper:.0f}%-{margin_at_lower:.0f}% margins. "
            f"{'Price spread is ' + str(round(price_spread_percent)) + '% (monitor closely)' if price_spread_percent >= 20 else 'Decent profit potential'}."
        )

    # CAUTIOUS: Thin margins OR high volatility
    if margin_at_upper >= 20:
        return (
            Recommendation.CAUTIOUS,
            RecommendationColor.YELLOW,
            f"Cautious: Only {margin_at_upper:.0f}%-{margin_at_lower:.0f}% margins. "
            f"{'High price volatility (' + str(round(price_spread_percent)) + '%). ' if price_spread_percent >= 30 else ''}"
            f"Buy only if liquidation cost is below ₹{round(min_price * 0.60):,}."
        )

    # DONT_BUY: Poor margins
    return (
        Recommendation.DONT_BUY,
        RecommendationColor.RED,
        f"Don't buy: Margins too thin ({margin_at_upper:.0f}%-{margin_at_lower:.0f}%). "
        f"Risk of loss. Need cost below ₹{round(min_price * 0.50):,} for profitability."
    )


def calculate_profit_at_price(cost_price: float, sell_price: float) -> Dict:
    """
    Calculate profit metrics for a given cost and sell price

    Args:
        cost_price: Purchase cost
        sell_price: Expected sell price

    Returns:
        Dict with profit, margin %, ROI %
    """
    profit = sell_price - cost_price
    margin_percent = (profit / sell_price) * 100 if sell_price > 0 else 0
    roi_percent = (profit / cost_price) * 100 if cost_price > 0 else 0

    return {
        "cost_price": round(cost_price, 2),
        "sell_price": round(sell_price, 2),
        "profit": round(profit, 2),
        "margin_percent": round(margin_percent, 1),
        "roi_percent": round(roi_percent, 1),
        "is_profitable": profit > 0,
    }


def test_pricing_engine():
    """Test function for pricing engine"""
    print("\n" + "="*60)
    print("Testing Pricing Engine")
    print("="*60 + "\n")

    # Test 1: Good deal (stable prices)
    print("Test 1: Good Deal Scenario")
    print("-" * 60)
    prices1 = [4999, 5199, 4899, 5099]  # Stable, around ₹5000
    result1 = calculate_cost_price(prices1)
    print(f"Market Prices: {prices1}")
    print(f"Suggested Cost: {result1['suggested_range']}")
    print(f"Expected Margin: {result1['margin_range']}")
    print(f"Recommendation: {result1['recommendation']} ({result1['recommendation_color']})")
    print(f"Reasoning: {result1['reasoning']}\n")

    # Test 2: High volatility
    print("Test 2: High Volatility Scenario")
    print("-" * 60)
    prices2 = [3999, 6999, 4499, 5999]  # High spread
    result2 = calculate_cost_price(prices2)
    print(f"Market Prices: {prices2}")
    print(f"Price Spread: ₹{result2['price_spread']} ({result2['price_spread_percent']}%)")
    print(f"Suggested Cost: {result2['suggested_range']}")
    print(f"Recommendation: {result2['recommendation']} ({result2['recommendation_color']})")
    print(f"Reasoning: {result2['reasoning']}\n")

    # Test 3: Poor deal (high prices)
    print("Test 3: Poor Deal Scenario")
    print("-" * 60)
    prices3 = [12999, 13999, 12499, 13499]  # High prices
    result3 = calculate_cost_price(prices3)
    print(f"Market Prices: {prices3}")
    print(f"Suggested Cost: {result3['suggested_range']}")
    print(f"Expected Margin: {result3['margin_range']}")
    print(f"Recommendation: {result3['recommendation']} ({result3['recommendation_color']})")
    print(f"Reasoning: {result3['reasoning']}\n")

    # Test 4: Profit calculator
    print("Test 4: Profit Calculator")
    print("-" * 60)
    profit = calculate_profit_at_price(cost_price=3000, sell_price=5000)
    print(f"Cost: ₹{profit['cost_price']}, Sell: ₹{profit['sell_price']}")
    print(f"Profit: ₹{profit['profit']}")
    print(f"Margin: {profit['margin_percent']}%")
    print(f"ROI: {profit['roi_percent']}%")
    print(f"Profitable: {'✅ Yes' if profit['is_profitable'] else '❌ No'}\n")

    print("="*60)


if __name__ == "__main__":
    test_pricing_engine()