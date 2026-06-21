# backend/database.py

# Seeding detailed localized demand profile for Madhya Pradesh cities
CITY_PROFILES = {
    "Indore": {
        "name": "Indore",
        "retail_density": 85,  # active retail stores and reseller count proxy
        "youth_percentage": 42.5, # percentage of population under 28
        "base_demand_coefficient": 0.95, # high sneaker culture multiplier
        "description": "Commercial capital of MP. Vibrant youth culture, active sneaker consignment culture, high purchasing power.",
        "local_interest_multiplier": 1.2
    },
    "Bhopal": {
        "name": "Bhopal",
        "retail_density": 58,
        "youth_percentage": 38.0,
        "base_demand_coefficient": 0.80,
        "description": "Administrative and educational hub. Steadily growing interest in streetwear, moderate-to-high purchasing density.",
        "local_interest_multiplier": 1.0
    },
    "Rau": {
        "name": "Rau",
        "retail_density": 22,
        "youth_percentage": 55.0, # High student presence from nearby universities & tech parks
        "base_demand_coefficient": 0.85,
        "description": "Suburban university corridor. Dense youth population, high interest in trending streetwear but highly budget-conscious.",
        "local_interest_multiplier": 1.15
    },
    "Mhow": {
        "name": "Mhow",
        "retail_density": 12,
        "youth_percentage": 29.0,
        "base_demand_coefficient": 0.55,
        "description": "Military cantonment zone. Prefers durable, high-performance athletic footwear over luxury hype sneakers.",
        "local_interest_multiplier": 0.75
    },
    "Dewas": {
        "name": "Dewas",
        "retail_density": 15,
        "youth_percentage": 33.0,
        "base_demand_coefficient": 0.50,
        "description": "Industrial corridor. Value-driven purchasing behavior, lower interest in premium resale segments.",
        "local_interest_multiplier": 0.65
    }
}

def get_city_profile(city_name: str):
    return CITY_PROFILES.get(city_name)
