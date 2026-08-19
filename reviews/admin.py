from django.contrib import admin
from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "overall_rating", "review_date")
    list_filter = ("review_date",)
    search_fields = ("product__name", "user__username", "tasting_notes")
