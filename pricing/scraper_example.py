"""
pricing/scraper_example.py

STEP-BY-STEP: this is the "automatic" data-entry path (path #1 of the two
you asked about). Path #2 — manual entry — is just a Django Admin form or a
small view where you type in price/product/URL yourself; it writes to the
exact same PriceListing model with source_type="manual".

This file shows the SHAPE of a scraper using requests + BeautifulSoup.
Run it as a management command or a Celery periodic task (see README).

IMPORTANT: check each site's robots.txt / terms of service, add delays
between requests, and set a real User-Agent. Sites can and do block scrapers
that hit them too aggressively.
"""
import time
import requests
from bs4 import BeautifulSoup

from whiskeys.models import WhiskeyProduct
from pricing.models import RetailSource, PriceListing
from pricing.services import evaluate_listing


def scrape_hiproof_product(url: str, product: WhiskeyProduct):
    """
    Pseudocode-level example. Replace the CSS selectors below with the
    real ones once you inspect hiproof.com's actual HTML — they will be
    different for every site.
    """
    headers = {"User-Agent": "Mozilla/5.0 (compatible; BarrelLedgerBot/1.0)"}
    resp = requests.get(url, headers=headers, timeout=10)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    # --- these selectors are PLACEHOLDERS, inspect the real page and swap them ---
    price_el = soup.select_one(".product-price")
    stock_el = soup.select_one(".stock-status")
    # -----------------------------------------------------------------------------

    if price_el is None:
        return None  # page structure changed or product not found; log and skip

    price = float(price_el.text.strip().replace("$", "").replace(",", ""))
    in_stock = bool(stock_el and "in stock" in stock_el.text.lower())

    source, _ = RetailSource.objects.get_or_create(
        name="Hi Proof",
        defaults={"base_url": "https://hiproof.com"},
    )

    listing = PriceListing.objects.create(
        product=product,
        retail_source=source,
        price=price,
        in_stock=in_stock,
        product_url=url,
        source_type=PriceListing.Source.SCRAPER,
    )
    evaluate_listing(listing)  # flags is_new_low / is_good_deal
    return listing


def run_scrape_job(url_to_product_map: dict):
    """
    Loops through {url: WhiskeyProduct} pairs with a polite delay between
    each request. This is what your Celery Beat schedule calls nightly.
    """
    for url, product in url_to_product_map.items():
        try:
            scrape_hiproof_product(url, product)
        except requests.RequestException as exc:
            print(f"Failed to scrape {url}: {exc}")  # swap for real logging
        time.sleep(2)  # be polite — don't hammer the site
