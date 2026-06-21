# backend/services/scrapers/__init__.py
"""
E-commerce price scrapers for Indian sneaker market
Supports: Amazon.in, Myntra.com, Flipkart.com, Ajio.com
"""

from .amazon_scraper import scrape_amazon
from .myntra_scraper import scrape_myntra
from .flipkart_scraper import scrape_flipkart
from .ajio_scraper import scrape_ajio

__all__ = [
    'scrape_amazon',
    'scrape_myntra',
    'scrape_flipkart',
    'scrape_ajio',
]