# backend/api_v2.py
"""
Phase 1 API Endpoints - Liquidation Lot Shoe-Biz
Focus: Identification + Live Prices + Trends + Sell Score + Cost Suggestion
"""

import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ShoeBizV2")

# Import services
from services.ai_engine import initialize_models, extract_style_code, identify_sneaker
from services.price_scraper import scrape_all_prices
from services.pricing_engine import calculate_cost_price
from services.cache_manager import (
    initialize_redis,
    get_cached_prices,
    set_cached_prices,
    get_cache_key,
    get_cache_stats
)
from services.trend_analyzer import get_cached_trends, initialize_pytrends
from services.sell_score_engine import calculate_sell_score
from services.city_data import get_all_cities

# Initialize FastAPI app
app = FastAPI(
    title="Liquidation Lot Shoe-Biz API v2",
    version="2.0.0",
    description="Phase 1 MVP: Sneaker identification, live prices, trends, sell score, and cost suggestions"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================
# Request/Response Models
# ============================================

class StyleCodeRequest(BaseModel):
    """Request to extract style code from size tag image"""
    image: str = Field(..., description="Base64 encoded image of size tag")


class StyleCodeResponse(BaseModel):
    """Response with extracted style codes"""
    style_codes: List[dict] = Field(default=[], description="Extracted style codes with confidence")
    all_text: List[str] = Field(default=[], description="All text detected in image")
    success: bool
    error: Optional[str] = None


class IdentifyRequest(BaseModel):
    """Request to identify sneaker from image"""
    image: str = Field(..., description="Base64 encoded image of sneaker (side profile)")


class IdentifyResponse(BaseModel):
    """Response with sneaker identification"""
    brand: Optional[str]
    model: Optional[str]
    colorway: Optional[str]
    confidence: float
    top_predictions: List[dict] = []
    success: bool
    error: Optional[str] = None


class GetTrendsRequest(BaseModel):
    """Request to get Google Trends data"""
    brand: str = Field(..., description="Sneaker brand")
    model: str = Field(..., description="Sneaker model")


class GetTrendsResponse(BaseModel):
    """Response with trend data"""
    trend_score: float = Field(..., description="Normalized trend score (0-1)")
    description: str = Field(..., description="Trend description")
    keywords: List[str] = Field(..., description="Keywords used for search")
    avg_scores: dict = Field(default={}, description="Average scores per keyword")
    recent_trend: str = Field(default="stable", description="increasing/decreasing/stable")
    cache_hit: bool = Field(default=False)
    success: bool = True


class CalculateSellScoreRequest(BaseModel):
    """Request to calculate sell score"""
    trend_score: float = Field(..., description="Google Trends score (0-1)")
    brand: str = Field(..., description="Sneaker brand")
    city: str = Field(..., description="Target city")
    live_prices: List[float] = Field(..., description="Market prices")
    sites_found: int = Field(..., description="Number of sites with prices")


class CalculateSellScoreResponse(BaseModel):
    """Response with sell score"""
    sell_score: float = Field(..., description="Sell score (0-10)")
    breakdown: dict = Field(..., description="Factor breakdown")
    weights: dict = Field(..., description="Weight percentages")
    recommendation: str = Field(..., description="Recommendation text")
    recommendation_badge: str = Field(..., description="Badge label")
    reasoning: str = Field(..., description="Detailed reasoning")
    city: str
    brand: str
    success: bool = True


class FetchPricesRequest(BaseModel):
    """Request to fetch live prices"""
    brand: str = Field(..., description="Sneaker brand (e.g., Nike, Adidas)")
    model: str = Field(..., description="Sneaker model (e.g., Air Force 1)")
    style_code: Optional[str] = Field(None, description="Optional style code for precise search")


class FetchPricesResponse(BaseModel):
    """Response with live prices from all sites"""
    sites: List[dict] = Field(..., description="Price data from each site")
    summary: dict = Field(..., description="Aggregated statistics")
    metadata: dict = Field(..., description="Scraping metadata")
    cache_hit: bool = Field(..., description="Whether data was from cache")
    success: bool = True


class CalculateCostRequest(BaseModel):
    """Request to calculate cost price"""
    live_prices: List[float] = Field(..., description="List of market prices")
    target_margin_min: Optional[float] = Field(0.30, description="Minimum target margin (default 30%)")
    target_margin_max: Optional[float] = Field(0.50, description="Maximum target margin (default 50%)")


class CalculateCostResponse(BaseModel):
    """Response with cost price suggestion"""
    suggested_lower: float
    suggested_upper: float
    suggested_range: str
    min_market_price: float
    max_market_price: float
    avg_market_price: float
    expected_margin_at_lower: float
    expected_margin_at_upper: float
    margin_range: str
    recommendation: str
    recommendation_color: str
    reasoning: str
    total_sites_compared: int
    success: bool = True


class CompleteScanRequest(BaseModel):
    """Complete scan request with both images"""
    profile_image: str = Field(..., description="Side profile image of sneaker")
    tag_image: str = Field(..., description="Size tag image inside sneaker")
    user_city: str = Field(..., description="User's selected city")


class CompleteScanResponse(BaseModel):
    """Complete scan response with all data"""
    # Sneaker details
    brand: Optional[str]
    model: Optional[str]
    colorway: Optional[str]
    style_code: Optional[str]
    full_name: Optional[str]

    # Identification confidence
    identification_confidence: float
    ocr_confidence: float

    # Sell score
    sell_score: float
    sell_score_breakdown: dict

    # Trend data
    trend_score: float
    trend_description: str

    # Live prices
    live_prices: dict
    min_price: Optional[float]
    price_sources: List[str]

    # Cost suggestion
    suggested_cost_lower: Optional[float]
    suggested_cost_upper: Optional[float]
    expected_profit_lower: Optional[float]
    expected_profit_upper: Optional[float]
    margin_percentage: str

    # Recommendation
    recommendation: str
    recommendation_color: str  # green, yellow, red

    # Status
    success: bool
    error: Optional[str] = None
    processing_time_seconds: float


# ============================================
# Startup Event (Load AI Models)
# ============================================

@app.on_event("startup")
async def startup_event():
    """Initialize AI models and Redis cache on server startup"""
    logger.info("🚀 Starting Liquidation Lot Shoe-Biz API v2...")
    logger.info("📦 Loading AI models (PaddleOCR + CLIP)...")

    try:
        initialize_models()
        logger.info("✅ AI models loaded successfully")
    except Exception as e:
        logger.error(f"❌ Failed to load AI models: {e}")
        logger.warning("⚠️  Server will start in fallback mode")

    # Initialize Redis cache
    logger.info("💾 Connecting to Redis cache...")
    redis_available = initialize_redis()
    if redis_available:
        logger.info("✅ Redis cache connected")
    else:
        logger.warning("⚠️  Redis not available, caching disabled")

    # Initialize PyTrends
    logger.info("📈 Initializing Google Trends client...")
    try:
        initialize_pytrends()
        logger.info("✅ PyTrends initialized")
    except Exception as e:
        logger.error(f"❌ Failed to initialize PyTrends: {e}")
        logger.warning("⚠️  Trend analysis will use fallback values")


# ============================================
# Health Check
# ============================================

@app.get("/")
def health_check():
    """Health check endpoint"""
    return {
        "status": "online",
        "service": "Liquidation Lot Shoe-Biz API v2",
        "version": "2.0.0",
        "phase": "Phase 1 MVP",
        "features": [
            "style_code_extraction",
            "sneaker_identification",
            "trend_analysis",
            "sell_score_calculation",
            "live_price_scraping",
            "cost_suggestion"
        ],
        "ai_models": {
            "paddleocr": "active",
            "clip": "active"
        }
    }


# ============================================
# Phase 1 Endpoints
# ============================================

@app.post("/api/v2/extract-style-code", response_model=StyleCodeResponse)
async def api_extract_style_code(request: StyleCodeRequest):
    """
    Extract style code from size tag image using PaddleOCR

    **Usage:**
    ```
    POST /api/v2/extract-style-code
    Body: {"image": "data:image/jpeg;base64,<base64_data>"}
    ```
    """
    logger.info("📸 Received style code extraction request")

    try:
        result = extract_style_code(request.image)

        if result['success'] and result['style_codes']:
            logger.info(f"✅ Extracted {len(result['style_codes'])} style codes")
        else:
            logger.warning("⚠️  No style codes found in image")

        return StyleCodeResponse(**result)

    except Exception as e:
        logger.error(f"❌ Style code extraction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/identify-sneaker", response_model=IdentifyResponse)
async def api_identify_sneaker(request: IdentifyRequest):
    """
    Identify sneaker brand, model, and colorway using CLIP

    **Usage:**
    ```
    POST /api/v2/identify-sneaker
    Body: {"image": "data:image/jpeg;base64,<base64_data>"}
    ```
    """
    logger.info("🔍 Received sneaker identification request")

    try:
        result = identify_sneaker(request.image)

        if result['success']:
            logger.info(f"✅ Identified: {result['brand']} {result['model']}")
        else:
            logger.warning("⚠️  Failed to identify sneaker")

        return IdentifyResponse(**result)

    except Exception as e:
        logger.error(f"❌ Sneaker identification failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/fetch-live-prices", response_model=FetchPricesResponse)
async def api_fetch_live_prices(request: FetchPricesRequest):
    """
    Fetch live prices from all 4 e-commerce sites (Amazon, Myntra, Flipkart, Ajio)
    Uses Redis caching with 24-hour TTL

    **Usage:**
    ```
    POST /api/v2/fetch-live-prices
    Body: {
        "brand": "Nike",
        "model": "Air Force 1",
        "style_code": "DD1503-101"
    }
    ```
    """
    logger.info(f"💰 Fetching live prices for {request.brand} {request.model}")

    try:
        # Generate cache key
        cache_key = get_cache_key(request.brand, request.model, request.style_code)

        # Check cache first
        cached_data = get_cached_prices(cache_key)

        if cached_data:
            logger.info("✅ Returning cached price data")
            return FetchPricesResponse(
                sites=cached_data["sites"],
                summary=cached_data["summary"],
                metadata=cached_data["metadata"],
                cache_hit=True
            )

        # Cache miss - scrape live prices
        logger.info("🔄 Cache miss - scraping live prices...")
        result = await scrape_all_prices(request.brand, request.model, request.style_code)

        # Store in cache
        set_cached_prices(cache_key, result, ttl_hours=24)

        return FetchPricesResponse(
            sites=result["sites"],
            summary=result["summary"],
            metadata=result["metadata"],
            cache_hit=False
        )

    except Exception as e:
        logger.error(f"❌ Failed to fetch live prices: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/calculate-cost-price", response_model=CalculateCostResponse)
async def api_calculate_cost_price(request: CalculateCostRequest):
    """
    Calculate suggested cost price for liquidation purchase
    Based on live market prices and target margins

    **Usage:**
    ```
    POST /api/v2/calculate-cost-price
    Body: {
        "live_prices": [4999, 5199, 4899, 5099],
        "target_margin_min": 0.30,
        "target_margin_max": 0.50
    }
    ```
    """
    logger.info(f"🧮 Calculating cost price for {len(request.live_prices)} market prices")

    try:
        result = calculate_cost_price(
            request.live_prices,
            request.target_margin_min,
            request.target_margin_max
        )

        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])

        return CalculateCostResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to calculate cost price: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v2/cache-stats")
async def api_cache_stats():
    """
    Get Redis cache statistics

    **Usage:**
    ```
    GET /api/v2/cache-stats
    ```
    """
    try:
        stats = get_cache_stats()
        return stats
    except Exception as e:
        logger.error(f"❌ Failed to get cache stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/get-trends", response_model=GetTrendsResponse)
async def api_get_trends(request: GetTrendsRequest):
    """
    Get Google Trends data for a sneaker
    Uses Redis caching with 12-hour TTL

    **Usage:**
    ```
    POST /api/v2/get-trends
    Body: {
        "brand": "Nike",
        "model": "Air Force 1"
    }
    ```
    """
    logger.info(f"📈 Fetching trends for {request.brand} {request.model}")

    try:
        result = await get_cached_trends(request.brand, request.model)

        return GetTrendsResponse(
            trend_score=result.get("trend_score", 0.5),
            description=result.get("description", "No data available"),
            keywords=result.get("keywords", []),
            avg_scores=result.get("avg_scores", {}),
            recent_trend=result.get("recent_trend", "stable"),
            cache_hit=result.get("cache_hit", False),
            success=result.get("success", False)
        )

    except Exception as e:
        logger.error(f"❌ Failed to fetch trends: {e}")
        # Return default values instead of error
        return GetTrendsResponse(
            trend_score=0.5,
            description="Unable to fetch trend data",
            keywords=[f"{request.brand} {request.model}"],
            success=False
        )


@app.post("/api/v2/calculate-sell-score", response_model=CalculateSellScoreResponse)
async def api_calculate_sell_score(request: CalculateSellScoreRequest):
    """
    Calculate sell score (0-10) for a sneaker in a specific city

    Formula: SS = 10 × (0.40×T + 0.30×M + 0.20×P + 0.10×A)

    **Usage:**
    ```
    POST /api/v2/calculate-sell-score
    Body: {
        "trend_score": 0.75,
        "brand": "Nike",
        "city": "Indore",
        "live_prices": [4999, 5199, 4899],
        "sites_found": 3
    }
    ```
    """
    logger.info(f"🎯 Calculating sell score for {request.brand} in {request.city}")

    try:
        result = calculate_sell_score(
            request.trend_score,
            request.brand,
            request.city,
            request.live_prices,
            request.sites_found
        )

        return CalculateSellScoreResponse(**result)

    except Exception as e:
        logger.error(f"❌ Failed to calculate sell score: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v2/cities")
async def api_get_cities():
    """
    Get list of supported cities

    **Usage:**
    ```
    GET /api/v2/cities
    ```
    """
    try:
        cities = get_all_cities()
        return {
            "cities": cities,
            "total": len(cities),
            "success": True
        }
    except Exception as e:
        logger.error(f"❌ Failed to get cities: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/scan-sneaker", response_model=CompleteScanResponse)
async def api_scan_sneaker(request: CompleteScanRequest):
    """
    Complete sneaker scan with all Phase 1 features:
    1. Extract style code (OCR)
    2. Identify brand/model (CLIP)
    3. Get trend data (PyTrends) - TODO Week 4
    4. Calculate sell score (custom algorithm) - TODO Week 4
    5. Scrape live prices (web scraping) - TODO Week 3
    6. Suggest cost price (calculation) - TODO Week 3

    **Usage:**
    ```
    POST /api/v2/scan-sneaker
    Body: {
        "profile_image": "data:image/jpeg;base64,<base64_data>",
        "tag_image": "data:image/jpeg;base64,<base64_data>",
        "user_city": "Indore"
    }
    ```
    """
    import time
    start_time = time.time()

    logger.info(f"📱 Complete scan request for city: {request.user_city}")

    try:
        # Step 1: Extract style code from tag image
        logger.info("Step 1/6: Extracting style code...")
        ocr_result = extract_style_code(request.tag_image)

        style_code = None
        ocr_confidence = 0.0
        if ocr_result['success'] and ocr_result['style_codes']:
            style_code = ocr_result['style_codes'][0]['code']
            ocr_confidence = ocr_result['style_codes'][0]['confidence']
            logger.info(f"  ✅ Style code: {style_code} ({ocr_confidence:.0%})")
        else:
            logger.warning("  ⚠️  No style code found")

        # Step 2: Identify sneaker from profile image
        logger.info("Step 2/6: Identifying sneaker...")
        identify_result = identify_sneaker(request.profile_image)

        brand = identify_result.get('brand')
        model = identify_result.get('model')
        colorway = identify_result.get('colorway')
        identification_confidence = identify_result.get('confidence', 0.0)

        if identify_result['success']:
            logger.info(f"  ✅ Identified: {brand} {model} {colorway or ''}")
        else:
            logger.warning("  ⚠️  Failed to identify sneaker")

        # Build full name
        full_name = f"{brand} {model}" if brand and model else None
        if colorway:
            full_name = f"{full_name} \"{colorway}\""

        # Step 3: Get trend data (NEW - Week 4)
        logger.info("Step 3/6: Fetching trend data...")
        trend_score = 0.5  # Default
        trend_description = "Moderate search interest"

        if brand and model:
            try:
                trend_data = await get_cached_trends(brand, model)
                trend_score = trend_data.get("trend_score", 0.5)
                trend_description = trend_data.get("description", "Moderate search interest")
                logger.info(f"  ✅ Trend score: {trend_score:.3f} ({trend_description})")
            except Exception as e:
                logger.warning(f"  ⚠️  Trend fetch failed: {e}, using default")
        else:
            logger.warning("  ⚠️  Skipping trend analysis (identification failed)")

        # Step 4: Calculate sell score (NEW - Week 4)
        logger.info("Step 4/6: Calculating sell score...")
        sell_score = 5.0  # Default
        sell_score_breakdown = {
            "trend_interest": 0.5,
            "city_market_affinity": 0.5,
            "price_availability": 0.5,
            "affordability_index": 0.5
        }

        # Step 5: Scrape live prices (NEW - Week 3)
        logger.info("Step 5/6: Scraping live prices...")
        live_prices_dict = {}
        min_price = None
        price_sources = []

        if brand and model:
            # Check cache first
            cache_key = get_cache_key(brand, model, style_code)
            cached_prices = get_cached_prices(cache_key)

            if cached_prices:
                logger.info("  ✅ Using cached price data")
                price_results = cached_prices
            else:
                # Scrape live prices
                price_results = await scrape_all_prices(brand, model, style_code)
                # Cache the results
                set_cached_prices(cache_key, price_results, ttl_hours=24)

            # Extract price data
            for site in price_results["sites"]:
                if site.get("price") and not site.get("error"):
                    live_prices_dict[site["site"].lower().replace(".in", "").replace(".com", "")] = site["price"]
                    price_sources.append(site["site"])

            min_price = price_results["summary"].get("min_price")

            if min_price:
                logger.info(f"  ✅ Found prices from {len(price_sources)} sites (min: ₹{min_price})")

                # NOW calculate sell score with complete data
                logger.info("Step 4 (Revisited): Calculating sell score with price data...")
                try:
                    valid_prices = list(live_prices_dict.values())
                    sell_score_result = calculate_sell_score(
                        trend_score=trend_score,
                        brand=brand,
                        city=request.user_city,
                        live_prices=valid_prices,
                        sites_found=len(price_sources)
                    )
                    sell_score = sell_score_result["sell_score"]
                    sell_score_breakdown = sell_score_result["breakdown"]
                    logger.info(f"  ✅ Sell score: {sell_score}/10 ({sell_score_result.get('recommendation_badge', 'N/A')})")
                except Exception as e:
                    logger.warning(f"  ⚠️  Sell score calculation failed: {e}, using default")
            else:
                logger.warning("  ⚠️  No prices found from scrapers")
        else:
            logger.warning("  ⚠️  Skipping price scraping (identification failed)")

        # Step 6: Calculate cost suggestion (NEW - Week 3)
        logger.info("Step 6/6: Calculating cost suggestion...")

        if min_price and len(live_prices_dict) > 0:
            # Use pricing engine
            valid_prices = list(live_prices_dict.values())
            cost_calc = calculate_cost_price(valid_prices)

            suggested_cost_lower = cost_calc.get("suggested_lower", min_price * 0.50)
            suggested_cost_upper = cost_calc.get("suggested_upper", min_price * 0.70)
            expected_profit_lower = min_price - suggested_cost_upper
            expected_profit_upper = min_price - suggested_cost_lower
            margin_percentage = cost_calc.get("margin_range", "30-50%")

            # Use recommendation from pricing engine
            recommendation = cost_calc.get("recommendation")
            recommendation_color = cost_calc.get("recommendation_color")

            # Add context from sell score
            if sell_score >= 8.5 and recommendation == "STRONG_BUY":
                recommendation = f"🔥 {recommendation}: {cost_calc.get('reasoning', '')}"
            elif sell_score >= 6.0:
                recommendation = f"✅ {recommendation}: {cost_calc.get('reasoning', '')}"
            else:
                recommendation = f"⚠️ {recommendation}: {cost_calc.get('reasoning', '')}"

            logger.info(f"  ✅ Cost range: ₹{suggested_cost_lower:.0f}-₹{suggested_cost_upper:.0f}")
        else:
            # Fallback to placeholder
            logger.warning("  ⚠️  Using fallback cost calculation")
            suggested_cost_lower = 2000.0
            suggested_cost_upper = 3000.0
            expected_profit_lower = 0.0
            expected_profit_upper = 0.0
            margin_percentage = "Unknown"
            recommendation = "⚠️ Cannot calculate - no market prices available"
            recommendation_color = "gray"

        processing_time = time.time() - start_time
        logger.info(f"✅ Scan complete in {processing_time:.2f} seconds")

        return CompleteScanResponse(
            # Sneaker details
            brand=brand,
            model=model,
            colorway=colorway,
            style_code=style_code,
            full_name=full_name,

            # Confidence
            identification_confidence=identification_confidence,
            ocr_confidence=ocr_confidence,

            # Sell score
            sell_score=sell_score,
            sell_score_breakdown=sell_score_breakdown,

            # Trends
            trend_score=trend_score,
            trend_description=trend_description,

            # Prices
            live_prices=live_prices,
            min_price=min_price,
            price_sources=price_sources,

            # Cost suggestion
            suggested_cost_lower=suggested_cost_lower,
            suggested_cost_upper=suggested_cost_upper,
            expected_profit_lower=expected_profit_lower,
            expected_profit_upper=expected_profit_upper,
            margin_percentage=margin_percentage,

            # Recommendation
            recommendation=recommendation,
            recommendation_color=recommendation_color,

            # Status
            success=True,
            processing_time_seconds=round(processing_time, 2)
        )

    except Exception as e:
        logger.error(f"❌ Complete scan failed: {e}")
        processing_time = time.time() - start_time

        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "processing_time": round(processing_time, 2)
            }
        )


# ============================================
# Run Server
# ============================================

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))

    uvicorn.run(
        "api_v2:app",
        host="0.0.0.0",
        port=port,
        reload=True,
        log_level="info"
    )
