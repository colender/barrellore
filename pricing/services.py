"""
pricing/services.py

Simple, explainable "is this a good price" logic — no ML needed.
Call `evaluate_listing()` right after creating a new PriceListing
(from either the scraper or a manual admin form).
"""
from django.db.models import Avg
from .models import PriceListing


def evaluate_listing(listing: PriceListing, lookback: int = 10) -> None:
    """
    Compares `listing` against the last `lookback` prices for the SAME
    product at the SAME retail source, and flags:
      - is_new_low: cheapest price seen so far at that source
      - is_good_deal: more than 10% below the trailing average
    Mutates and saves `listing` in place.
    """
    history = (
        PriceListing.objects
        .filter(product=listing.product, retail_source=listing.retail_source)
        .exclude(pk=listing.pk)
        .order_by("-scraped_at")[:lookback]
    )

    if not history:
        # first time we've ever seen this product/source combo — nothing to compare against
        listing.is_new_low = True
        listing.save(update_fields=["is_new_low"])
        return

    lowest_seen = min(h.price for h in history)
    avg_price = history.aggregate(avg=Avg("price"))["avg"]

    listing.is_new_low = listing.price < lowest_seen
    listing.is_good_deal = listing.price < (avg_price * 0.9)  # >10% below trailing average
    listing.save(update_fields=["is_new_low", "is_good_deal"])
