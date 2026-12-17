"""Unit tests for the StudentUser model and manager."""
from django.test import TestCase

from accounts.models import StudentUser


class StudentUserModelTests(TestCase):
    """Verify custom email-based StudentUser creation and normalization."""

    def test_create_student_user_normalizes_email(self) -> None:
        user = StudentUser.objects.create_user(
            email="Aarav.Patel@College.EDU",
            full_name="  Aarav Patel ",
            password="StrongPassword123!",
            contact_number=" 9876543210 ",
        )
        self.assertEqual(user.email, "aarav.patel@college.edu")
        self.assertEqual(user.full_name, "Aarav Patel")
        self.assertEqual(user.contact_number, "9876543210")
        self.assertTrue(user.check_password("StrongPassword123!"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_create_superuser_sets_staff_and_superuser(self) -> None:
        admin_user = StudentUser.objects.create_superuser(
            email="admin@college.edu",
            full_name="Campus Admin",
            password="AdminPassword123!",
        )
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)
        self.assertTrue(admin_user.is_active)

    def test_create_user_requires_email_and_name(self) -> None:
        with self.assertRaises(ValueError):
            StudentUser.objects.create_user(email="", full_name="Student", password="Password123!")
        with self.assertRaises(ValueError):
            StudentUser.objects.create_user(email="s@college.edu", full_name="   ", password="Password123!")
