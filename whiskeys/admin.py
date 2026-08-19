from django.contrib import admin
from .models import Distillery, Brand, WhiskeyProduct, WhiskeyImage, SourcingRule


class WhiskeyImageInline(admin.TabularInline):
    """Lets you upload multiple images right on the WhiskeyProduct edit page."""
    model = WhiskeyImage
    extra = 1


@admin.register(WhiskeyProduct)
class WhiskeyProductAdmin(admin.ModelAdmin):
    list_display = ("name", "brand", "distillery", "batch_or_barrel_code", "msrp", "is_limited_release")
    list_filter = ("spirit_type", "is_limited_release", "distillery")
    search_fields = ("name", "brand__name", "batch_or_barrel_code")
    inlines = [WhiskeyImageInline]


@admin.register(SourcingRule)
class SourcingRuleAdmin(admin.ModelAdmin):
    # This is where you'll type in your entire NBC MASTER BARREL KEY by hand,
    # one row per line of your original list.
    list_display = ("label", "min_code", "max_code", "source_text", "confidence")
    list_filter = ("confidence",)
    ordering = ("min_code",)


admin.site.register(Distillery)
admin.site.register(Brand)
