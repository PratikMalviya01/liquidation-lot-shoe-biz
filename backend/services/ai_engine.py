# backend/services/ai_engine.py
"""
AI Engine for Sneaker Identification (Phase 1)
Uses PaddleOCR for style code extraction and CLIP for visual identification
100% Cost-Free - No API keys required
"""

import os
import re
import logging
from typing import Dict, List, Optional, Tuple
from PIL import Image
import io
import base64

logger = logging.getLogger("AIEngine")

# Global model instances (loaded once on startup)
_ocr_model = None
_clip_model = None
_clip_processor = None


def initialize_models():
    """
    Initialize PaddleOCR and CLIP models on first use
    Models download automatically (~500MB total)
    """
    global _ocr_model, _clip_model, _clip_processor

    if _ocr_model is None:
        try:
            from paddleocr import PaddleOCR
            logger.info("Initializing PaddleOCR (first run will download models ~150MB)...")

            # PaddleOCR initialization with minimal parameters (compatible with v3.6.0+)
            _ocr_model = PaddleOCR(lang='en')
            logger.info("✅ PaddleOCR initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize PaddleOCR: {e}")
            raise

    if _clip_model is None:
        try:
            from transformers import CLIPProcessor, CLIPModel
            import torch

            logger.info("Initializing CLIP model (first run will download ~350MB)...")
            model_name = "openai/clip-vit-base-patch32"
            _clip_processor = CLIPProcessor.from_pretrained(model_name)
            _clip_model = CLIPModel.from_pretrained(model_name)

            # Set to evaluation mode (no training)
            _clip_model.eval()

            logger.info("✅ CLIP model initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize CLIP: {e}")
            raise


def base64_to_image(base64_string: str) -> Image.Image:
    """
    Convert base64 string to PIL Image
    Handles data URI format: data:image/jpeg;base64,<data>
    """
    try:
        # Remove data URI prefix if present
        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]

        # Decode base64
        image_data = base64.b64decode(base64_string)
        image = Image.open(io.BytesIO(image_data))

        # Convert to RGB if necessary (CLIP expects RGB)
        if image.mode != 'RGB':
            image = image.convert('RGB')

        return image
    except Exception as e:
        logger.error(f"Failed to decode base64 image: {e}")
        raise ValueError(f"Invalid base64 image data: {e}")


def extract_style_code(base64_image: str) -> Dict:
    """
    Extract style code from sneaker size tag using PaddleOCR

    Args:
        base64_image: Base64 encoded image of size tag

    Returns:
        {
            'style_codes': [{'code': 'DD1503-101', 'confidence': 0.96}],
            'all_text': ['NIKE', 'DD1503-101', 'US 10', ...],
            'success': True
        }
    """
    initialize_models()

    try:
        # Convert base64 to image
        image = base64_to_image(base64_image)

        # Save temporarily for PaddleOCR (it needs a file path)
        temp_path = "/tmp/size_tag_temp.jpg"
        image.save(temp_path, format='JPEG')

        # Run OCR
        result = _ocr_model.ocr(temp_path, cls=True)

        if not result or not result[0]:
            return {
                'style_codes': [],
                'all_text': [],
                'success': False,
                'error': 'No text detected in image'
            }

        # Parse OCR results
        style_codes = []
        all_text = []

        for line in result[0]:
            text = line[1][0]  # Extracted text
            confidence = line[1][1]  # Confidence score

            all_text.append(text)

            # Check if this matches style code pattern
            if is_style_code(text):
                style_codes.append({
                    'code': text.upper(),
                    'confidence': round(confidence, 3)
                })

        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)

        logger.info(f"OCR extracted {len(style_codes)} style codes from {len(all_text)} text elements")

        return {
            'style_codes': style_codes,
            'all_text': all_text,
            'success': True
        }

    except Exception as e:
        logger.error(f"Style code extraction failed: {e}")
        return {
            'style_codes': [],
            'all_text': [],
            'success': False,
            'error': str(e)
        }


def is_style_code(text: str) -> bool:
    """
    Check if text matches common sneaker style code patterns

    Common patterns:
    - Nike: DD1503-101, CW2288-111, FN7664-100
    - Adidas: GY7657, B75806, FY2903
    - Jordan: 555088-105, CD6578-017
    """
    text = text.upper().strip()

    # Pattern 1: Nike format (2 letters + 4 digits + dash + 3 digits)
    nike_pattern = r'^[A-Z]{2}\d{4}-\d{3}$'

    # Pattern 2: Adidas format (1-2 letters + 4-5 digits)
    adidas_pattern = r'^[A-Z]{1,2}\d{4,5}$'

    # Pattern 3: Jordan format (6 digits + dash + 3 digits)
    jordan_pattern = r'^\d{6}-\d{3}$'

    # Pattern 4: Generic (contains dash with numbers on both sides)
    generic_pattern = r'^[A-Z0-9]{4,8}-[A-Z0-9]{2,4}$'

    patterns = [nike_pattern, adidas_pattern, jordan_pattern, generic_pattern]

    return any(re.match(pattern, text) for pattern in patterns)


def identify_sneaker(base64_image: str) -> Dict:
    """
    Identify sneaker brand, model, and colorway using CLIP zero-shot classification

    Args:
        base64_image: Base64 encoded image of sneaker (side profile)

    Returns:
        {
            'brand': 'Nike',
            'model': 'Dunk Low',
            'colorway': 'Black/White',
            'confidence': 0.85,
            'top_predictions': [
                {'label': 'Nike Dunk Low', 'score': 0.85},
                {'label': 'Nike Air Force 1', 'score': 0.12},
                ...
            ]
        }
    """
    initialize_models()

    try:
        import torch

        # Convert base64 to image
        image = base64_to_image(base64_image)

        # Define candidate labels (zero-shot classification)
        # Brand labels
        brand_labels = [
            "Nike sneaker", "Adidas sneaker", "Jordan sneaker",
            "Puma sneaker", "New Balance sneaker", "Reebok sneaker",
            "Yeezy sneaker", "Converse sneaker", "Vans sneaker",
            "Asics sneaker", "Saucony sneaker", "Under Armour sneaker"
        ]

        # Identify brand first
        inputs = _clip_processor(
            text=brand_labels,
            images=image,
            return_tensors="pt",
            padding=True
        )

        with torch.no_grad():
            outputs = _clip_model(**inputs)
            probs = outputs.logits_per_image.softmax(dim=1)[0]

        # Get top brand
        brand_idx = probs.argmax().item()
        brand_confidence = probs[brand_idx].item()
        brand = brand_labels[brand_idx].replace(" sneaker", "")

        # Now identify model based on brand
        model_labels = get_model_labels(brand)

        inputs = _clip_processor(
            text=model_labels,
            images=image,
            return_tensors="pt",
            padding=True
        )

        with torch.no_grad():
            outputs = _clip_model(**inputs)
            model_probs = outputs.logits_per_image.softmax(dim=1)[0]

        # Get top models
        top_k = min(5, len(model_labels))
        top_indices = model_probs.topk(top_k).indices

        top_predictions = [
            {
                'label': model_labels[idx].replace(f"{brand} ", ""),
                'score': round(model_probs[idx].item(), 3)
            }
            for idx in top_indices
        ]

        # Extract model and colorway from top prediction
        model_full = top_predictions[0]['label']
        model, colorway = parse_model_colorway(model_full)

        logger.info(f"CLIP identified: {brand} {model} ({brand_confidence:.2%} confidence)")

        return {
            'brand': brand,
            'model': model,
            'colorway': colorway,
            'confidence': round(brand_confidence, 3),
            'top_predictions': top_predictions,
            'success': True
        }

    except Exception as e:
        logger.error(f"Sneaker identification failed: {e}")
        return {
            'brand': None,
            'model': None,
            'colorway': None,
            'confidence': 0.0,
            'top_predictions': [],
            'success': False,
            'error': str(e)
        }


def get_model_labels(brand: str) -> List[str]:
    """
    Return model labels for a specific brand (for CLIP classification)
    """
    brand = brand.lower()

    if "nike" in brand:
        return [
            f"{brand} Dunk Low",
            f"{brand} Dunk High",
            f"{brand} Air Force 1",
            f"{brand} Air Force 1 Low",
            f"{brand} Air Max 1",
            f"{brand} Air Max 90",
            f"{brand} Air Max 95",
            f"{brand} Air Max 97",
            f"{brand} Blazer Mid",
            f"{brand} Cortez",
            f"{brand} Pegasus",
            f"{brand} React",
            f"{brand} Air Zoom",
            f"{brand} SB Dunk"
        ]
    elif "jordan" in brand or "air jordan" in brand:
        return [
            f"Air Jordan 1 High",
            f"Air Jordan 1 Low",
            f"Air Jordan 1 Mid",
            f"Air Jordan 3",
            f"Air Jordan 4",
            f"Air Jordan 5",
            f"Air Jordan 6",
            f"Air Jordan 11",
            f"Air Jordan 12",
            f"Air Jordan 13"
        ]
    elif "adidas" in brand:
        return [
            f"{brand} Yeezy Boost 350",
            f"{brand} Yeezy Boost 700",
            f"{brand} Samba",
            f"{brand} Gazelle",
            f"{brand} Superstar",
            f"{brand} Stan Smith",
            f"{brand} Ultraboost",
            f"{brand} NMD",
            f"{brand} Forum",
            f"{brand} Handball Spezial"
        ]
    elif "new balance" in brand:
        return [
            f"{brand} 550",
            f"{brand} 574",
            f"{brand} 990",
            f"{brand} 992",
            f"{brand} 993",
            f"{brand} 2002R",
            f"{brand} 327"
        ]
    else:
        # Generic models
        return [
            f"{brand} low top sneaker",
            f"{brand} high top sneaker",
            f"{brand} mid top sneaker",
            f"{brand} running shoe",
            f"{brand} basketball shoe",
            f"{brand} skate shoe"
        ]


def parse_model_colorway(full_label: str) -> Tuple[str, Optional[str]]:
    """
    Parse model and colorway from full label
    Example: "Dunk Low Black/White" -> ("Dunk Low", "Black/White")
    """
    # Common colorway patterns
    colorways = [
        "Black/White", "White/Black", "Triple White", "Triple Black",
        "Chicago", "Bred", "Royal", "Shadow", "Panda",
        "University Blue", "Court Purple", "Pine Green",
        "Red/White", "Blue/White", "Grey/White"
    ]

    for colorway in colorways:
        if colorway.lower() in full_label.lower():
            model = full_label.replace(colorway, "").strip()
            return model, colorway

    # No colorway detected
    return full_label, None


def test_ai_engine():
    """
    Test function to verify AI engine works
    """
    print("Testing AI Engine initialization...")
    initialize_models()
    print("✅ All models loaded successfully!")
    print(f"OCR Model: {_ocr_model is not None}")
    print(f"CLIP Model: {_clip_model is not None}")


if __name__ == "__main__":
    # Run test
    test_ai_engine()
