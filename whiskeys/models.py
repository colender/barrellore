"""
whiskeys/models.py

This is the MASTER CATALOG — one row per distinct whiskey/bourbon that exists
in the world (e.g. "Blanton's Single Barrel", "Booker's 2023-02"), NOT one row
per bottle a user owns. Users' personal bottles live in collections/models.py
and point back (ForeignKey) to a row here.

Why split it this way:
- 1,000 users who all own "Weller Antique 107" should NOT create 1,000 copies
  of the mash bill, distillery, ABV, etc. They each just get one row in
  UserBottle that points at this ONE WhiskeyProduct row.
- This is also the table your Discord bot and web catalog search query.
"""

from django.db import models
from django.utils.text import slugify


class Distillery(models.Model):
    """
    Where the juice actually comes from. Separate table because many brands
    (NBC, Willett, private labels) source from the same handful of distilleries
    (MGP, Barton, Heaven Hill, etc). This is what your NBC barrel-code lookup
    ultimately resolves TO.
    """
    name = models.CharField(max_length=120, unique=True)  # e.g. "MGP Ingredients"
    location = models.CharField(max_length=120, blank=True)  # e.g. "Lawrenceburg, IN"
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "distilleries"

    def __str__(self):
        return self.name


class Brand(models.Model):
    """e.g. 'Knob Creek', 'New Riff', 'Blanton's'. Groups WhiskeyProducts."""
    name = models.CharField(max_length=120, unique=True)
    website = models.URLField(blank=True)

    def __str__(self):
        return self.name


class WhiskeyProduct(models.Model):
    """
    One row = one distinct product/expression. Example rows:
      - "Booker's" / "2023-02" batch
      - "Weller" / "Antique 107" (no batch, standard release)
    This is the row a UserBottle and a Review both point to.
    """
    class SpiritType(models.TextChoices):
        BOURBON = "bourbon", "Bourbon"
        RYE = "rye", "Rye"
        TENNESSEE = "tennessee", "Tennessee Whiskey"
        SCOTCH = "scotch", "Scotch"
        OTHER = "other", "Other"

    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=200)  # "Antique 107", "Single Barrel"
    slug = models.SlugField(max_length=220, unique=True, blank=True)

    spirit_type = models.CharField(max_length=20, choices=SpiritType.choices, default=SpiritType.BOURBON)
    distillery = models.ForeignKey(Distillery, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="products")
    mash_bill_note = models.CharField(max_length=200, blank=True)  # "21% rye MGP mash bill"

    abv = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)  # 45.0
    proof = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)  # 90.0
    age_statement_years = models.PositiveSmallIntegerField(null=True, blank=True)

    msrp = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    # For NBC-style batch/barrel codes printed on the bottle, e.g. "1612"
    batch_or_barrel_code = models.CharField(max_length=50, blank=True, db_index=True)

    is_limited_release = models.BooleanField(default=False)
    release_year = models.PositiveSmallIntegerField(null=True, blank=True)

    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Same brand can't have two identical products
        unique_together = [("brand", "name", "batch_or_barrel_code")]
        ordering = ["brand__name", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = f"{self.brand.name}-{self.name}-{self.batch_or_barrel_code}".strip("-")
            self.slug = slugify(base)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.brand.name} {self.name}"


def whiskey_image_upload_path(instance, filename):
    """
    Builds a per-whiskey folder so images never collide and stay organized
    on disk/S3, e.g.: whiskeys/blantons-single-barrel/a1b2c3.jpg
    Django calls this automatically whenever an image is saved.
    """
    ext = filename.split(".")[-1]
    return f"whiskeys/{instance.product.slug}/{instance.pk or 'new'}.{ext}"


class WhiskeyImage(models.Model):
    """
    A whiskey can have multiple images (front label, back label, box, barrel
    stamp close-up). One-to-many, not a single ImageField on WhiskeyProduct.
    """
    product = models.ForeignKey(WhiskeyProduct, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to=whiskey_image_upload_path)
    is_primary = models.BooleanField(default=False)  # which one shows in list views
    caption = models.CharField(max_length=200, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "uploaded_at"]


class SourcingRule(models.Model):
    """
    This is your NBC MASTER BARREL KEY, modeled as data instead of a hardcoded
    dict — so you can edit it in Django Admin without touching code, and the
    Discord bot + website both query the SAME table.

    A batch code like "1612" gets matched by finding the rule where
    min_code <= 1612 <= max_code (see whiskeys/services.py below).
    """
    class Confidence(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmed"
        RUMORED = "rumored", "Rumored"
        NDA = "nda", "Under NDA / Unconfirmed"

    label = models.CharField(max_length=50)  # "16xx", "C1-C6", "51xxx"
    min_code = models.IntegerField()
    max_code = models.IntegerField()
    source_distillery = models.ForeignKey(Distillery, on_delete=models.SET_NULL, null=True, blank=True)
    source_text = models.CharField(max_length=200)  # raw text if distillery isn't a clean FK match
    mash_bill_note = models.CharField(max_length=200, blank=True)  # "36% rye", "95/5"
    confidence = models.CharField(max_length=10, choices=Confidence.choices, default=Confidence.RUMORED)
    notes = models.TextField(blank=True)  # "same as 3xxx, different distillation date"

    class Meta:
        ordering = ["min_code"]

    def __str__(self):
        return f"{self.label} -> {self.source_text} ({self.confidence})"
