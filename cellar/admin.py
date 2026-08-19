from django.contrib import admin
from .models import UserBottle


@admin.register(UserBottle)
class UserBottleAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "status", "fill_percent", "purchase_price", "added_at")
    list_filter = ("status", "is_private_pick")
    search_fields = ("product__name", "user__username")
