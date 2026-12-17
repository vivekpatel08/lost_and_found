"""DRF serializers for CampusFind authentication, categories, and item reports."""
from typing import Any

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.models import StudentUser
from items.models import Category, FoundItem, LostItem

MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def _clean_location(value: str, label: str) -> str:
    """Trim and validate minimum length for a campus location string."""
    cleaned = value.strip()
    if len(cleaned) < 2:
        raise serializers.ValidationError(f"{label} must be at least 2 characters.")
    return cleaned


class StudentUserSerializer(serializers.ModelSerializer):
    """Public-safe serializer for authenticated student profile details."""

    class Meta:
        model = StudentUser
        fields = ("id", "email", "full_name", "contact_number", "date_joined")
        read_only_fields = fields


class RegisterSerializer(serializers.Serializer):
    """Validate student registration fields and create a StudentUser."""

    full_name = serializers.CharField(max_length=150, trim_whitespace=True)
    email = serializers.EmailField(max_length=255)
    contact_number = serializers.CharField(
        max_length=20,
        required=False,
        allow_blank=True,
        default="",
        trim_whitespace=True,
    )
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    confirm_password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate_full_name(self, value: str) -> str:
        """Ensure student name is not empty after trimming."""
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("Student name must be at least 2 characters.")
        return cleaned

    def validate_email(self, value: str) -> str:
        """Normalize college email and ensure uniqueness."""
        normalized = value.strip().lower()
        if StudentUser.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError("A student with this college email is already registered.")
        return normalized

    def validate_contact_number(self, value: str) -> str:
        """Validate optional contact number format."""
        cleaned = value.strip()
        if cleaned and (len(cleaned) < 7 or not all(ch.isdigit() or ch in "+- " for ch in cleaned)):
            raise serializers.ValidationError("Enter a valid contact number.")
        return cleaned

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Verify matching passwords and enforce Django password validators."""
        password = attrs.get("password", "")
        confirm_password = attrs.get("confirm_password", "")

        if password != confirm_password:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})

        candidate_user = StudentUser(
            email=attrs.get("email", ""),
            full_name=attrs.get("full_name", ""),
            contact_number=attrs.get("contact_number", ""),
        )
        try:
            validate_password(password, user=candidate_user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})

        return attrs

    def create(self, validated_data: dict[str, Any]) -> StudentUser:
        """Create and return the registered StudentUser."""
        validated_data.pop("confirm_password", None)
        return StudentUser.objects.create_user(
            email=validated_data["email"],
            full_name=validated_data["full_name"],
            password=validated_data["password"],
            contact_number=validated_data.get("contact_number", ""),
        )


class LoginSerializer(serializers.Serializer):
    """Authenticate student credentials using college email and password."""

    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Verify email/password combination and active account status."""
        email = attrs.get("email", "").strip().lower()
        password = attrs.get("password", "")

        user = authenticate(
            request=self.context.get("request"),
            username=email,
            password=password,
        )
        if user is None:
            raise serializers.ValidationError("Invalid college email or password.")
        if not user.is_active:
            raise serializers.ValidationError("This account is inactive.")

        attrs["user"] = user
        return attrs


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for campus item categories."""

    class Meta:
        model = Category
        fields = ("id", "name", "description")
        read_only_fields = fields


class BaseItemReportSerializer(serializers.ModelSerializer):
    """Shared validation and nested display fields for lost and found item reports."""

    reporter_name = serializers.CharField(source="reporter.full_name", read_only=True)
    reporter_email = serializers.EmailField(source="reporter.email", read_only=True)
    reporter_contact = serializers.CharField(source="reporter.contact_number", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    image_url = serializers.SerializerMethodField()

    def get_image_url(self, obj: Any) -> str | None:
        """Return absolute URL for the uploaded image if present."""
        if not getattr(obj, "image", None):
            return None
        request = self.context.get("request")
        if request is not None:
            return request.build_absolute_uri(obj.image.url)
        return obj.image.url

    def validate_item_name(self, value: str) -> str:
        """Ensure item name is meaningful."""
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("Item name must be at least 2 characters.")
        return cleaned

    def validate_description(self, value: str) -> str:
        """Ensure description is not blank."""
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise serializers.ValidationError("Please provide at least 5 characters in the description.")
        return cleaned

    def validate_image(self, value: Any) -> Any:
        """Enforce maximum 5 MB upload size for item photos."""
        if value is not None and value.size > MAX_IMAGE_SIZE_BYTES:
            raise serializers.ValidationError("Image size must not exceed 5 MB.")
        return value


class LostItemSerializer(BaseItemReportSerializer):
    """Serializer for creating, viewing, updating, and deleting lost item reports."""

    class Meta:
        model = LostItem
        fields = (
            "id",
            "item_name",
            "category",
            "category_name",
            "description",
            "lost_date",
            "lost_location",
            "image",
            "image_url",
            "reporter",
            "reporter_name",
            "reporter_email",
            "reporter_contact",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "reporter", "created_at", "updated_at")

    def validate_lost_location(self, value: str) -> str:
        """Ensure lost location is non-empty after trimming."""
        return _clean_location(value, "Lost location")


class FoundItemSerializer(BaseItemReportSerializer):
    """Serializer for creating, viewing, updating, and deleting found item reports."""

    class Meta:
        model = FoundItem
        fields = (
            "id",
            "item_name",
            "category",
            "category_name",
            "description",
            "found_date",
            "found_location",
            "image",
            "image_url",
            "reporter",
            "reporter_name",
            "reporter_email",
            "reporter_contact",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "reporter", "created_at", "updated_at")

    def validate_found_location(self, value: str) -> str:
        """Ensure found location is non-empty after trimming."""
        return _clean_location(value, "Found location")
