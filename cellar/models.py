"""
collections/models.py

This is what powers the "MY INVENTORY" grid and "COLLECTION AT A GLANCE"
panel in your mockup. Each row = one physical bottle one user owns
(or wants — wishlist counts too).
"""
from django.conf import settings
from django.db import models
from whiskeys.models import WhiskeyProduct


def user_bottle_photo_path(instance, filename):
    """User's OWN photo of their physical bottle (different from the catalog
    stock photos in WhiskeyImage) — e.g. condition, fill line, their barcode sticker."""
    ext = filename.split(".")[-1]
    return f"user_bottles/{instance.user_id}/{instance.pk or 'new'}.{ext}"


class UserBottle(models.Model):
    """
    One physical bottle. Maps directly to the tabs in your mockup:
    ALL / OPEN / SEALED / WISHLIST / FINISHED
    """
    class Status(models.TextChoices):
        SEALED = "sealed", "Sealed"
        OPEN = "open", "Open"
        FINISHED = "finished", "Finished"
        WISHLIST = "wishlist", "Wishlist"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bottles")
    product = models.ForeignKey(WhiskeyProduct, on_delete=models.PROTECT, related_name="owned_by")

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SEALED)

    # "63%" fill level shown as a progress bar in the mockup
    fill_percent = models.PositiveSmallIntegerField(default=100)  # 0-100

    purchase_date = models.DateField(null=True, blank=True)
    purchase_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    purchase_location = models.CharField(max_length=200, blank=True)  # "location tracking" feature

    # barrel/pick-specific details, e.g. a store's private single barrel pick
    barrel_number = models.CharField(max_length=50, blank=True)
    is_private_pick = models.BooleanField(default=False)
    pick_details = models.TextField(blank=True)

    # for "Estimated Value" and price-tracking against current market
    current_estimated_value = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    photo = models.ImageField(upload_to=user_bottle_photo_path, null=True, blank=True)

    added_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-added_at"]
        indexes = [models.Index(fields=["user", "status"])]  # fast "OPEN (42)" tab counts

    def __str__(self):
        return f"{self.product} ({self.get_status_display()}) - {self.user}"
