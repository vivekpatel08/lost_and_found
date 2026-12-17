"""Custom DRF permission classes for CampusFind."""
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView


class IsReporterOrReadOnly(permissions.BasePermission):
    """Allow read access to authenticated users, but restrict edits/deletes to the reporter."""

    message = "You can only modify or delete your own item reports."

    def has_object_permission(self, request: Request, view: APIView, obj: object) -> bool:
        if request.method in permissions.SAFE_METHODS:
            return True
        return getattr(obj, "reporter_id", None) == getattr(request.user, "id", None)
