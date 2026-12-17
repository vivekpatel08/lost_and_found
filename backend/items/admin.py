"""Admin configuration for Category, LostItem, and FoundItem."""
from django.contrib import admin

from items.models import Category, FoundItem, LostItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Admin view for item categories."""

    list_display = ("name", "description", "created_at")
    search_fields = ("name",)


@admin.register(LostItem)
class LostItemAdmin(admin.ModelAdmin):
    """Admin view for lost item reports."""

    list_display = ("item_name", "category", "lost_location", "lost_date", "reporter", "created_at")
    list_filter = ("category", "lost_date", "created_at")
    search_fields = ("item_name", "description", "lost_location", "reporter__email", "reporter__full_name")
    readonly_fields = ("created_at", "updated_at")


@admin.register(FoundItem)
class FoundItemAdmin(admin.ModelAdmin):
    """Admin view for found item reports."""

    list_display = ("item_name", "category", "found_location", "found_date", "reporter", "created_at")
    list_filter = ("category", "found_date", "created_at")
    search_fields = ("item_name", "description", "found_location", "reporter__email", "reporter__full_name")
    readonly_fields = ("created_at", "updated_at")
