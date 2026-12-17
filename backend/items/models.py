"""Database models for campus categories, lost items, and found items."""
import uuid
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def validate_not_future_date(value: date) -> None:
    """Reject dates later than today's local date."""
    if value > timezone.localdate():
        raise ValidationError("Date cannot be in the future.")


def _build_item_image_path(folder: str, filename: str) -> str:
    """Generate a collision-free relative path inside MEDIA_ROOT."""
    extension = Path(filename).suffix.lower() or ".jpg"
    return f"{folder}/{uuid.uuid4().hex}{extension}"


def lost_item_image_path(instance: "LostItem", filename: str) -> str:
    """Upload path callback for LostItem images."""
    return _build_item_image_path("lost_items", filename)


def found_item_image_path(instance: "FoundItem", filename: str) -> str:
    """Upload path callback for FoundItem images."""
    return _build_item_image_path("found_items", filename)


class Category(models.Model):
    """Item category such as Electronics, ID Cards, Books, or Keys."""

    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    def __str__(self) -> str:
        return self.name


class BaseCampusItem(models.Model):
    """Shared abstract fields for both lost and found item reports."""

    item_name = models.CharField(max_length=150)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class LostItem(BaseCampusItem):
    """Report submitted by a student who lost an item on campus."""

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lost_items",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="lost_items",
    )
    lost_date = models.DateField(validators=[validate_not_future_date])
    lost_location = models.CharField(max_length=200)
    image = models.ImageField(
        upload_to=lost_item_image_path,
        blank=True,
        null=True,
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["item_name"]),
            models.Index(fields=["lost_date"]),
            models.Index(fields=["-created_at"]),
        ]

    def __str__(self) -> str:
        return f"[LOST] {self.item_name} ({self.lost_location})"


class FoundItem(BaseCampusItem):
    """Report submitted by a student who found an item on campus."""

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="found_items",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="found_items",
    )
    found_date = models.DateField(validators=[validate_not_future_date])
    found_location = models.CharField(max_length=200)
    image = models.ImageField(
        upload_to=found_item_image_path,
        blank=True,
        null=True,
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["item_name"]),
            models.Index(fields=["found_date"]),
            models.Index(fields=["-created_at"]),
        ]

    def __str__(self) -> str:
        return f"[FOUND] {self.item_name} ({self.found_location})"
