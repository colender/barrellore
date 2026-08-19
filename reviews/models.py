"""
reviews/models.py

Powers "RECENT POUR" and "TASTING SNAPSHOT" in the mockup — including that
5-point radar chart (Nose / Palate / Finish / Value / Proof-Heat) and the
overall star rating.
"""
from django.conf import settings
from django.db import models
from whiskeys.models import WhiskeyProduct
from cellar.models import UserBottle


class Review(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    product = models.ForeignKey(WhiskeyProduct, on_delete=models.CASCADE, related_name="reviews")

    # optional link to the SPECIFIC bottle reviewed (useful when a product has
    # bottle-to-bottle variance, e.g. single barrel picks)
    bottle = models.ForeignKey(UserBottle, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviews")

    review_date = models.DateField()  # "the date they review it" - explicitly requested

    # Overall star rating shown big in the UI (e.g. 4.5)
    overall_rating = models.DecimalField(max_digits=3, decimal_places=1)  # 0.0 - 5.0

    # The 5 axes of the radar chart in the mockup
    nose_rating = models.PositiveSmallIntegerField(null=True, blank=True)     # 1-10
    palate_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    finish_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    value_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    proof_heat_rating = models.PositiveSmallIntegerField(null=True, blank=True)

    tasting_notes = models.TextField()  # free-text notes, e.g. "rich oak, vanilla, caramel..."

    pour_date = models.DateField(null=True, blank=True)  # when they actually drank it (vs review_date = when written)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-review_date"]
        # one review per user per bottle-instance keeps things simple;
        # remove this constraint if you want to allow multiple reviews over time
        unique_together = [("user", "bottle")]

    def __str__(self):
        return f"{self.user} - {self.product} - {self.overall_rating}★"
