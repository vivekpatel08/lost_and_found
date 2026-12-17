"""Unit tests for Category, LostItem, and FoundItem models."""
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from accounts.models import StudentUser
from items.models import Category, FoundItem, LostItem


class ItemModelTests(TestCase):
    """Verify Category, LostItem, and FoundItem constraints and validation."""

    def setUp(self) -> None:
        self.student = StudentUser.objects.create_user(
            email="student@college.edu",
            full_name="Riya Sharma",
            password="StrongPassword123!",
        )
        self.category = Category.objects.create(name="Electronics", description="Gadgets")

    def test_lost_and_found_items_create_cleanly(self) -> None:
        today = timezone.localdate()
        lost = LostItem.objects.create(
            reporter=self.student,
            category=self.category,
            item_name="Scientific Calculator",
            description="Black Casio fx-991EX",
            lost_date=today,
            lost_location="Library 2nd Floor",
        )
        found = FoundItem.objects.create(
            reporter=self.student,
            category=self.category,
            item_name="USB Drive",
            description="SanDisk 32GB silver",
            found_date=today,
            found_location="Lab 3",
        )
        self.assertIn("LOST", str(lost))
        self.assertIn("FOUND", str(found))

    def test_future_date_validation_rejects_tomorrow(self) -> None:
        tomorrow = timezone.localdate() + timedelta(days=1)
        lost = LostItem(
            reporter=self.student,
            category=self.category,
            item_name="Earbuds",
            description="White case",
            lost_date=tomorrow,
            lost_location="Cafeteria",
        )
        with self.assertRaises(ValidationError):
            lost.full_clean()
