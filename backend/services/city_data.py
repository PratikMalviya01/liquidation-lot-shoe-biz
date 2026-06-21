# backend/services/city_data.py
"""
Madhya Pradesh City Market Data
Demographic and market affinity data for 5 target cities
"""

from typing import Dict, Optional
from enum import Enum


class CityTier(str, Enum):
    """City tier classification"""
    TIER_1 = "Tier 1"  # Metro (not applicable for MP)
    TIER_2 = "Tier 2"  # Major cities
    TIER_3 = "Tier 3"  # Smaller towns


class City(str, Enum):
    """Supported cities in Madhya Pradesh"""
    INDORE = "Indore"
    BHOPAL = "Bhopal"
    RAU = "Rau"
    MHOW = "Mhow"
    DEWAS = "Dewas"


# City demographic and market data
CITY_DATA: Dict[str, Dict] = {
    "Indore": {
        "tier": CityTier.TIER_2,
        "population": 3_500_000,  # Metro area
        "avg_monthly_income": 35_000,  # INR per household
        "youth_percentage": 42,  # % population 18-35
        "sneaker_culture": "high",  # high/medium/low
        "brand_affinity": {
            "Nike": 0.85,  # 0-1 scale
            "Adidas": 0.80,
            "Jordan": 0.75,
            "Puma": 0.70,
            "Reebok": 0.65,
            "New Balance": 0.55,
            "Converse": 0.60,
            "Vans": 0.50,
        },
        "market_characteristics": [
            "Commercial hub of MP",
            "High brand awareness",
            "Active sneaker market",
            "Strong purchasing power",
            "Fashion-conscious youth"
        ],
        "selling_velocity": "fast",  # fast/medium/slow
        "price_sensitivity": "low",  # low/medium/high
    },

    "Bhopal": {
        "tier": CityTier.TIER_2,
        "population": 2_500_000,  # Metro area
        "avg_monthly_income": 32_000,  # INR per household
        "youth_percentage": 40,  # % population 18-35
        "sneaker_culture": "medium-high",
        "brand_affinity": {
            "Nike": 0.75,
            "Adidas": 0.70,
            "Jordan": 0.60,
            "Puma": 0.65,
            "Reebok": 0.60,
            "New Balance": 0.45,
            "Converse": 0.55,
            "Vans": 0.40,
        },
        "market_characteristics": [
            "State capital",
            "Government jobs dominant",
            "Moderate brand awareness",
            "Growing sneaker market",
            "Conservative spending"
        ],
        "selling_velocity": "medium",
        "price_sensitivity": "medium",
    },

    "Rau": {
        "tier": CityTier.TIER_3,
        "population": 150_000,
        "avg_monthly_income": 22_000,  # INR per household
        "youth_percentage": 35,  # % population 18-35
        "sneaker_culture": "low-medium",
        "brand_affinity": {
            "Nike": 0.55,
            "Adidas": 0.50,
            "Jordan": 0.35,
            "Puma": 0.55,
            "Reebok": 0.50,
            "New Balance": 0.30,
            "Converse": 0.40,
            "Vans": 0.25,
        },
        "market_characteristics": [
            "Satellite town of Indore",
            "Growing middle class",
            "Price-conscious buyers",
            "Limited brand awareness",
            "Practical over fashion"
        ],
        "selling_velocity": "medium-slow",
        "price_sensitivity": "high",
    },

    "Mhow": {
        "tier": CityTier.TIER_3,
        "population": 90_000,
        "avg_monthly_income": 28_000,  # Higher due to military presence
        "youth_percentage": 30,  # Lower due to military demographics
        "sneaker_culture": "medium",
        "brand_affinity": {
            "Nike": 0.65,  # Military prefers quality
            "Adidas": 0.60,
            "Jordan": 0.45,
            "Puma": 0.60,
            "Reebok": 0.55,
            "New Balance": 0.50,  # Popular with military
            "Converse": 0.45,
            "Vans": 0.30,
        },
        "market_characteristics": [
            "Military cantonment town",
            "Quality over brand preference",
            "Stable income base",
            "Functional footwear preferred",
            "Limited fashion influence"
        ],
        "selling_velocity": "slow-medium",
        "price_sensitivity": "medium",
    },

    "Dewas": {
        "tier": CityTier.TIER_3,
        "population": 300_000,
        "avg_monthly_income": 20_000,  # INR per household
        "youth_percentage": 33,  # % population 18-35
        "sneaker_culture": "low",
        "brand_affinity": {
            "Nike": 0.45,
            "Adidas": 0.40,
            "Jordan": 0.25,
            "Puma": 0.50,
            "Reebok": 0.45,
            "New Balance": 0.25,
            "Converse": 0.35,
            "Vans": 0.20,
        },
        "market_characteristics": [
            "Religious and agricultural town",
            "Conservative market",
            "Low disposable income",
            "Price is primary factor",
            "Limited brand awareness"
        ],
        "selling_velocity": "slow",
        "price_sensitivity": "very high",
    },
}


def get_city_data(city: str) -> Optional[Dict]:
    """
    Get demographic and market data for a city

    Args:
        city: City name (case-insensitive)

    Returns:
        City data dict, or None if city not found
    """
    # Normalize city name
    city_normalized = city.strip().title()

    return CITY_DATA.get(city_normalized)


def get_brand_affinity(city: str, brand: str) -> float:
    """
    Get brand affinity score for a specific city and brand

    Args:
        city: City name
        brand: Brand name (e.g., "Nike", "Adidas")

    Returns:
        Affinity score 0-1, or 0.5 (default) if not found
    """
    city_data = get_city_data(city)

    if not city_data:
        return 0.5  # Default medium affinity

    # Normalize brand name
    brand_normalized = brand.strip().title()

    return city_data["brand_affinity"].get(brand_normalized, 0.5)


def get_city_market_score(city: str) -> float:
    """
    Calculate overall market score for a city (0-1)
    Based on: income, youth %, sneaker culture, velocity

    Args:
        city: City name

    Returns:
        Market score 0-1
    """
    city_data = get_city_data(city)

    if not city_data:
        return 0.5  # Default

    # Normalize income (20k-35k range → 0-1)
    income_score = min((city_data["avg_monthly_income"] - 20_000) / 15_000, 1.0)

    # Youth percentage (25-45% range → 0-1)
    youth_score = min((city_data["youth_percentage"] - 25) / 20, 1.0)

    # Sneaker culture (categorical → numeric)
    culture_map = {
        "low": 0.2,
        "low-medium": 0.4,
        "medium": 0.5,
        "medium-high": 0.7,
        "high": 0.9,
    }
    culture_score = culture_map.get(city_data["sneaker_culture"], 0.5)

    # Velocity (categorical → numeric)
    velocity_map = {
        "slow": 0.3,
        "slow-medium": 0.45,
        "medium-slow": 0.55,
        "medium": 0.6,
        "fast": 0.9,
    }
    velocity_score = velocity_map.get(city_data["selling_velocity"], 0.5)

    # Weighted average
    market_score = (
        income_score * 0.30 +
        youth_score * 0.20 +
        culture_score * 0.30 +
        velocity_score * 0.20
    )

    return round(market_score, 3)


def get_affordability_threshold(city: str) -> float:
    """
    Get price threshold for affordability (in INR)
    Based on city's average income

    Args:
        city: City name

    Returns:
        Price threshold in INR (3-5% of monthly income)
    """
    city_data = get_city_data(city)

    if not city_data:
        return 1500.0  # Default threshold

    # 4% of monthly income as sneaker budget
    threshold = city_data["avg_monthly_income"] * 0.04

    return round(threshold, 0)


def get_all_cities() -> list:
    """Get list of all supported cities"""
    return list(CITY_DATA.keys())


def test_city_data():
    """Test function for city data"""
    print("\n" + "="*60)
    print("Testing City Market Data")
    print("="*60 + "\n")

    for city in get_all_cities():
        print(f"City: {city}")
        print("-" * 60)

        data = get_city_data(city)
        print(f"  Tier: {data['tier']}")
        print(f"  Population: {data['population']:,}")
        print(f"  Avg Income: ₹{data['avg_monthly_income']:,}/month")
        print(f"  Youth %: {data['youth_percentage']}%")
        print(f"  Sneaker Culture: {data['sneaker_culture']}")
        print(f"  Velocity: {data['selling_velocity']}")
        print(f"  Price Sensitivity: {data['price_sensitivity']}")

        # Market score
        market_score = get_city_market_score(city)
        print(f"  Market Score: {market_score:.3f}")

        # Affordability threshold
        threshold = get_affordability_threshold(city)
        print(f"  Affordability Threshold: ₹{threshold:,.0f}")

        # Brand affinities
        print(f"  Brand Affinities:")
        print(f"    Nike: {get_brand_affinity(city, 'Nike'):.2f}")
        print(f"    Adidas: {get_brand_affinity(city, 'Adidas'):.2f}")
        print(f"    Jordan: {get_brand_affinity(city, 'Jordan'):.2f}")

        print()

    print("="*60)


if __name__ == "__main__":
    test_city_data()