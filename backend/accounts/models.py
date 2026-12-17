"""Custom StudentUser model and manager for email-based authentication."""
from typing import Any

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models


class StudentUserManager(BaseUserManager["StudentUser"]):
    """Manager for creating standard students and admin superusers."""

    def create_user(
        self,
        email: str,
        full_name: str,
        password: str | None = None,
        contact_number: str = "",
        **extra_fields: Any,
    ) -> "StudentUser":
        """Create and save a regular StudentUser with a college email."""
        if not email:
            raise ValueError("College email address is required.")
        if not full_name or not full_name.strip():
            raise ValueError("Student name is required.")

        normalized_email = self.normalize_email(email).lower()
        user = self.model(
            email=normalized_email,
            full_name=full_name.strip(),
            contact_number=contact_number.strip(),
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        full_name: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "StudentUser":
        """Create and save a Django admin superuser."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(
            email=email,
            full_name=full_name,
            password=password,
            **extra_fields,
        )


class StudentUser(AbstractBaseUser, PermissionsMixin):
    """Custom user model representing a campus student."""

    email = models.EmailField(max_length=255, unique=True)
    full_name = models.CharField(max_length=150)
    contact_number = models.CharField(max_length=20, blank=True, default="")
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = StudentUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        ordering = ["-date_joined"]
        verbose_name = "Student"
        verbose_name_plural = "Students"

    def __str__(self) -> str:
        return f"{self.full_name} ({self.email})"
