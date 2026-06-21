# backend/schemas.py
from pydantic import BaseModel, Field
from typing import List, Optional

class ScanRequest(BaseModel):
    image: str = Field(..., description="Base64 encoded string of the shoe profile image")

class ScanResponse(BaseModel):
    is_shoe: bool = Field(..., description="Is the item identified as a shoe?")
    brand: Optional[str] = Field(None, description="Identified brand (e.g. Nike, Adidas)")
    model: Optional[str] = Field(None, description="Identified shoe model (e.g. Jordan 1 Retro High)")
    colorway: Optional[str] = Field(None, description="Colorway details")
    style_code: Optional[str] = Field(None, description="Extracted unique style/manufacturing code")
    confidence: float = Field(..., description="Classification confidence score (0 to 1)")

class VerifyRequest(BaseModel):
    profile_image: str = Field(..., description="Base64 lateral view image")
    tag_image: str = Field(..., description="Base64 size tag image")
    insole_image: Optional[str] = Field(None, description="Base64 insole or stitching image")
    style_code: str = Field(..., description="Confirmed style code of the shoe")

class VerifyResponse(BaseModel):
    verdict: str = Field(..., description="Authenticity verdict: 'Legit', 'Suspicious', or 'Counterfeit'")
    confidence_score: float = Field(..., description="Confidence in the verdict (0 to 100)")
    details: str = Field(..., description="Detailed analytical review outlining stitching, tag typography, and proportions")
    tag_match: bool = Field(..., description="Does the size tag font and spacing match standard references?")
    stitching_pass: bool = Field(..., description="Does internal/external stitching meet factory standards?")
    shape_pass: bool = Field(..., description="Does the structural proportion of the shoe match authentic reference models?")

class DemandRequest(BaseModel):
    brand: str
    model: str
    style_code: str
    city: str

class SellScoreBreakdown(BaseModel):
    trend_score: float = Field(..., description="Google Search trends interest score out of 10")
    retail_affinity: float = Field(..., description="City specific demographic retail match out of 10")
    price_premium: float = Field(..., description="Market resale markup premium out of 10")
    scarcity_score: float = Field(..., description="Local inventory scarcity score out of 10")

class DemandResponse(BaseModel):
    city: str
    sell_score: float = Field(..., description="Aggregate Sell Score from 0 to 10")
    breakdown: SellScoreBreakdown
    retail_price: float = Field(..., description="Original retail price in INR")
    resell_price: float = Field(..., description="Average resell price in INR")
    estimated_profit: float = Field(..., description="Estimated resell profit margin in INR")
    verdict: str = Field(..., description="Market verdict: 'Immediate Flip', 'High Volume Seller', 'Slow Volume', or 'Deadstock'")
    description: str = Field(..., description="Summary explanation of the demand in the specified city")
