"""
pricing/models.py

Handles BOTH data-entry paths you asked about:
  1. Scraped listings (source='scraper', added automatically by a Celery job)
  2. Manual entries (source='manual', typed in by you/an admin for a new
     release before any scraper has picked it up)

Both funnel into the same PriceListing table, distinguished by `source`.
"""
from django.db import models
from whiskeys.models import WhiskeyProduct


class RetailSource(models.Model):
    """A site you pull prices from: hiproof.com, remedyliquors.com, etc."""
    name = models.CharField(max_length=100, unique=True)
    base_url = models.URLField()
    is_active = models.BooleanField(default=True)  # turn off a scraper without deleting history

    def __str__(self):
        return self.name


class PriceListing(models.Model):
    """
    One snapshot of "this whiskey costs $X at this site, in/out of stock,
    as of this time." You keep EVERY snapshot (not just the latest) so you
    can build price-history charts and detect "is this a new low price."
    """
    class Source(models.TextChoices):
        SCRAPER = "scraper", "Scraped"
        MANUAL = "manual", "Manual Entry"

    product = models.ForeignKey(WhiskeyProduct, on_delete=models.CASCADE, related_name="price_listings")
    retail_source = models.ForeignKey(RetailSource, on_delete=models.CASCADE, related_name="listings")

    price = models.DecimalField(max_digits=8, decimal_places=2)
    in_stock = models.BooleanField(default=True)
    product_url = models.URLField(max_length=500)

    source_type = models.CharField(max_length=10, choices=Source.choices, default=Source.SCRAPER)
    scraped_at = models.DateTimeField(auto_now_add=True)  # when THIS row was recorded

    # Filled in by a small nightly job that compares this price against
    # trailing history for the same product+source (see pricing/services.py)
    is_new_low = models.BooleanField(default=False)
    is_good_deal = models.BooleanField(default=False)

    class Meta:
        ordering = ["-scraped_at"]
        indexes = [models.Index(fields=["product", "retail_source", "scraped_at"])]

    def __str__(self):
        return f"{self.product} @ {self.retail_source} - ${self.price}"
