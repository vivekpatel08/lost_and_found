"""End-to-end REST API tests for CampusFind auth, items, images, search, and permissions."""
import io
import tempfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import StudentUser
from items.models import Category


def _make_test_image(name: str = "sample.png", color: str = "blue") -> SimpleUploadedFile:
    """Create a valid in-memory PNG upload for testing ImageField endpoints."""
    buffer = io.BytesIO()
    img = Image.new("RGB", (32, 32), color=color)
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type="image/png")


class CampusFindAPITests(APITestCase):
    """Verify registration, login, logout, item CRUD, image upload, search, and authorization."""

    def setUp(self) -> None:
        self.temp_media = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_media.cleanup)
        self.media_override = override_settings(MEDIA_ROOT=self.temp_media.name)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)

        self.cat_electronics = Category.objects.create(name="Electronics")
        self.cat_keys = Category.objects.create(name="Keys")
        self.today = timezone.localdate().isoformat()

    def _register_and_auth(
        self,
        email: str,
        full_name: str,
        password: str = "CampusPass123!",
        contact_number: str = "9876543210",
    ) -> str:
        res = self.client.post(
            reverse("api-register"),
            {
                "full_name": full_name,
                "email": email,
                "contact_number": contact_number,
                "password": password,
                "confirm_password": password,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)
        return res.data["token"]

    def test_registration_login_logout_and_protected_access(self) -> None:
        # Unauthenticated access must fail
        me_res = self.client.get(reverse("api-profile"))
        self.assertEqual(me_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Password mismatch must fail
        mismatch = self.client.post(
            reverse("api-register"),
            {
                "full_name": "Aarav",
                "email": "aarav@college.edu",
                "password": "CampusPass123!",
                "confirm_password": "WrongPassword!",
            },
            format="json",
        )
        self.assertEqual(mismatch.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid registration
        token = self._register_and_auth("aarav@college.edu", "Aarav Patel")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

        profile = self.client.get(reverse("api-profile"))
        self.assertEqual(profile.status_code, status.HTTP_200_OK)
        self.assertEqual(profile.data["user"]["email"], "aarav@college.edu")

        # Duplicate registration must fail
        dup = self.client.post(
            reverse("api-register"),
            {
                "full_name": "Aarav Duplicate",
                "email": "AARAV@college.edu",
                "password": "CampusPass123!",
                "confirm_password": "CampusPass123!",
            },
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Logout revokes token
        logout_res = self.client.post(reverse("api-logout"))
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)
        after_logout = self.client.get(reverse("api-profile"))
        self.assertEqual(after_logout.status_code, status.HTTP_401_UNAUTHORIZED)

        # Login issues fresh token
        self.client.credentials()
        login_res = self.client.post(
            reverse("api-login"),
            {"email": "aarav@college.edu", "password": "CampusPass123!"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn("token", login_res.data)

    def test_lost_and_found_crud_image_upload_search_and_permissions(self) -> None:
        token_a = self._register_and_auth("usera@college.edu", "Student A")
        token_b = self._register_and_auth("userb@college.edu", "Student B")

        # Student A creates a LostItem with image
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_a}")
        lost_res = self.client.post(
            reverse("lost-item-list"),
            {
                "item_name": "Blue Calculator",
                "category": self.cat_electronics.id,
                "description": "Casio fx-991EX with name sticker",
                "lost_date": self.today,
                "lost_location": "Central Library",
                "image": _make_test_image("calc.png", "blue"),
            },
            format="multipart",
        )
        self.assertEqual(lost_res.status_code, status.HTTP_201_CREATED, lost_res.data)
        lost_id = lost_res.data["id"]
        self.assertIsNotNone(lost_res.data["image_url"])

        # Student B creates a FoundItem with image
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_b}")
        found_res = self.client.post(
            reverse("found-item-list"),
            {
                "item_name": "Hostel Room Keys",
                "category": self.cat_keys.id,
                "description": "Two brass keys on red keychain",
                "found_date": self.today,
                "found_location": "Main Cafeteria",
                "image": _make_test_image("keys.png", "red"),
            },
            format="multipart",
        )
        self.assertEqual(found_res.status_code, status.HTTP_201_CREATED, found_res.data)
        found_id = found_res.data["id"]

        # Student B cannot edit or delete Student A's LostItem
        forbidden_patch = self.client.patch(
            reverse("lost-item-detail", args=[lost_id]),
            {"lost_location": "Hacked Location"},
            format="json",
        )
        self.assertEqual(forbidden_patch.status_code, status.HTTP_403_FORBIDDEN)

        forbidden_delete = self.client.delete(reverse("lost-item-detail", args=[lost_id]))
        self.assertEqual(forbidden_delete.status_code, status.HTTP_403_FORBIDDEN)

        # Search and filter across unified /api/items/
        all_res = self.client.get(reverse("api-all-items"))
        self.assertEqual(all_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(all_res.data), 2)

        search_res = self.client.get(reverse("api-all-items"), {"search": "Calculator"})
        self.assertEqual(len(search_res.data), 1)
        self.assertEqual(search_res.data[0]["status"], "LOST")

        loc_res = self.client.get(reverse("api-all-items"), {"location": "Cafeteria", "status": "found"})
        self.assertEqual(len(loc_res.data), 1)
        self.assertEqual(loc_res.data[0]["item_name"], "Hostel Room Keys")

        cat_res = self.client.get(reverse("api-all-items"), {"category": self.cat_keys.id})
        self.assertEqual(len(cat_res.data), 1)

        mine_b_res = self.client.get(reverse("api-all-items"), {"mine": "true"})
        self.assertEqual(len(mine_b_res.data), 1)
        self.assertEqual(mine_b_res.data[0]["id"], found_id)

        # Dashboard counts for Student A
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_a}")
        dash_res = self.client.get(reverse("api-dashboard"))
        self.assertEqual(dash_res.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_res.data["total_lost"], 1)
        self.assertEqual(dash_res.data["total_found"], 1)
        self.assertEqual(dash_res.data["my_lost"], 1)
        self.assertEqual(dash_res.data["my_found"], 0)

        # Student A updates own report with new image and verifies old image cleanup
        old_files = list(Path(self.temp_media.name).rglob("*.png"))
        self.assertEqual(len(old_files), 2)

        patch_res = self.client.patch(
            reverse("lost-item-detail", args=[lost_id]),
            {
                "lost_location": "Library 3rd Floor",
                "image": _make_test_image("calc_new.png", "green"),
            },
            format="multipart",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["lost_location"], "Library 3rd Floor")
        after_patch_files = list(Path(self.temp_media.name).rglob("*.png"))
        self.assertEqual(len(after_patch_files), 2)

        # Student A deletes own report and image file is removed
        del_res = self.client.delete(reverse("lost-item-detail", args=[lost_id]))
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        after_del_files = list(Path(self.temp_media.name).rglob("*.png"))
        self.assertEqual(len(after_del_files), 1)

        # Verify StudentUser exists cleanly
        self.assertEqual(StudentUser.objects.count(), 2)
