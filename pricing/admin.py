from django.contrib import admin
from .models import RetailSource, PriceListing


@admin.register(PriceListing)
class PriceListingAdmin(admin.ModelAdmin):
    # This screen doubles as your "manual entry" path for new releases:
    # add a row here with source_type="manual" the moment a bottle drops.
    list_display = ("product", "retail_source", "price", "in_stock", "source_type", "is_good_deal", "scraped_at")
    list_filter = ("source_type", "in_stock", "is_good_deal", "retail_source")
    search_fields = ("product__name",)


admin.site.register(RetailSource)
