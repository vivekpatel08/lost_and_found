"""Admin configuration for StudentUser."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from accounts.models import StudentUser


@admin.register(StudentUser)
class StudentUserAdmin(UserAdmin):
    """Admin panel layout for email-authenticated StudentUser."""

    model = StudentUser
    list_display = ("email", "full_name", "contact_number", "is_staff", "is_active", "date_joined")
    list_filter = ("is_staff", "is_active", "date_joined")
    search_fields = ("email", "full_name", "contact_number")
    ordering = ("-date_joined",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Student Info", {"fields": ("full_name", "contact_number")}),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Important Dates", {"fields": ("last_login", "date_joined")}),
    )
    readonly_fields = ("last_login", "date_joined")

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "contact_number", "password1", "password2", "is_staff", "is_active"),
            },
        ),
    )
