"""API views for CampusFind health, authentication, categories, and item reports."""
from typing import Any

from django.db import DatabaseError, connection
from django.db.models import Q, QuerySet
from rest_framework import generics, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.views import APIView

from accounts.models import StudentUser
from api.permissions import IsReporterOrReadOnly
from api.serializers import (
    CategorySerializer,
    FoundItemSerializer,
    LoginSerializer,
    LostItemSerializer,
    RegisterSerializer,
    StudentUserSerializer,
)
from items.models import Category, FoundItem, LostItem


def _filter_item_queryset(
    queryset: QuerySet,
    request: Request,
    location_field: str,
) -> QuerySet:
    """Apply shared query-parameter filters to LostItem or FoundItem querysets."""
    params = request.query_params

    if params.get("mine", "").lower() == "true":
        queryset = queryset.filter(reporter=request.user)

    category_id = params.get("category", "").strip()
    if category_id.isdigit():
        queryset = queryset.filter(category_id=int(category_id))

    search = params.get("search", "").strip()
    if search:
        queryset = queryset.filter(
            Q(item_name__icontains=search) | Q(description__icontains=search)
        )

    location = params.get("location", "").strip()
    if location and location_field:
        queryset = queryset.filter(**{f"{location_field}__icontains": location})

    return queryset


def _normalize_item_records(
    queryset: QuerySet,
    serializer_class: type[BaseSerializer],
    request: Request,
    status_label: str,
    date_field: str,
    location_field: str,
) -> list[dict[str, Any]]:
    """Serialize LostItem or FoundItem queryset into a unified feed representation."""
    serialized = serializer_class(queryset, many=True, context={"request": request}).data
    normalized: list[dict[str, Any]] = []
    for row in serialized:
        normalized.append(
            {
                "id": row["id"],
                "status": status_label,
                "item_name": row["item_name"],
                "category": row["category"],
                "category_name": row["category_name"],
                "description": row["description"],
                "event_date": row[date_field],
                "location": row[location_field],
                "image_url": row["image_url"],
                "reporter": row["reporter"],
                "reporter_name": row["reporter_name"],
                "reporter_email": row["reporter_email"],
                "reporter_contact": row["reporter_contact"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
        )
    return normalized


def _build_auth_payload(user: StudentUser) -> dict[str, object]:
    """Create or fetch an auth token and return serialized user payload."""
    token, _ = Token.objects.get_or_create(user=user)
    return {
        "token": token.key,
        "user": StudentUserSerializer(user).data,
    }


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request: Request) -> Response:
    """Verify Django REST Framework and MySQL database connectivity."""
    try:
        connection.ensure_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError as exc:
        return Response(
            {
                "status": "error",
                "service": "CampusFind API",
                "database": "disconnected",
                "detail": str(exc),
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(
        {
            "status": "ok",
            "service": "CampusFind API",
            "database": "connected",
        },
        status=status.HTTP_200_OK,
    )


class RegisterAPIView(APIView):
    """Register a new student account and issue an authentication token."""

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "message": "Registration successful.",
                **_build_auth_payload(user),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(APIView):
    """Authenticate an existing student and return an API token."""

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        return Response(
            {
                "message": "Login successful.",
                **_build_auth_payload(user),
            },
            status=status.HTTP_200_OK,
        )


class LogoutAPIView(APIView):
    """Revoke the active authentication token for the current student."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        if request.auth is not None:
            request.auth.delete()
        return Response({"message": "Logged out successfully."}, status=status.HTTP_200_OK)


class ProfileAPIView(APIView):
    """Return the authenticated student's profile details."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(
            {"user": StudentUserSerializer(request.user).data},
            status=status.HTTP_200_OK,
        )


class CategoryListAPIView(generics.ListAPIView):
    """List available campus item categories."""

    permission_classes = [IsAuthenticated]
    serializer_class = CategorySerializer
    queryset = Category.objects.all()


class BaseItemReportViewSet(viewsets.ModelViewSet):
    """Shared CRUD, filtering, ownership, and media cleanup for item reports."""

    permission_classes = [IsAuthenticated, IsReporterOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    location_field: str = ""

    def get_queryset(self) -> QuerySet:
        return _filter_item_queryset(super().get_queryset(), self.request, self.location_field)

    def perform_create(self, serializer: BaseSerializer) -> None:
        serializer.save(reporter=self.request.user)

    def perform_update(self, serializer: BaseSerializer) -> None:
        instance = self.get_object()
        old_image_name = instance.image.name if instance.image else ""
        old_storage = instance.image.storage if instance.image else None
        updated_instance = serializer.save()
        new_image_name = updated_instance.image.name if updated_instance.image else ""
        if (
            "image" in serializer.validated_data
            and old_image_name
            and old_storage is not None
            and old_image_name != new_image_name
        ):
            old_storage.delete(old_image_name)

    def perform_destroy(self, instance: object) -> None:
        image_field = getattr(instance, "image", None)
        if image_field:
            image_field.delete(save=False)
        instance.delete()


class LostItemViewSet(BaseItemReportViewSet):
    """CRUD API endpoints for LostItem reports."""

    queryset = LostItem.objects.select_related("category", "reporter").all()
    serializer_class = LostItemSerializer
    location_field = "lost_location"


class FoundItemViewSet(BaseItemReportViewSet):
    """CRUD API endpoints for FoundItem reports."""

    queryset = FoundItem.objects.select_related("category", "reporter").all()
    serializer_class = FoundItemSerializer
    location_field = "found_location"


class AllItemsAPIView(APIView):
    """Return unified, searchable, and filterable list of Lost and Found items."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        status_filter = request.query_params.get("status", "all").strip().lower()
        results: list[dict[str, Any]] = []

        if status_filter in ("all", "lost", ""):
            lost_qs = _filter_item_queryset(
                LostItem.objects.select_related("category", "reporter").all(),
                request,
                "lost_location",
            )
            results.extend(
                _normalize_item_records(
                    lost_qs,
                    LostItemSerializer,
                    request,
                    status_label="LOST",
                    date_field="lost_date",
                    location_field="lost_location",
                )
            )

        if status_filter in ("all", "found", ""):
            found_qs = _filter_item_queryset(
                FoundItem.objects.select_related("category", "reporter").all(),
                request,
                "found_location",
            )
            results.extend(
                _normalize_item_records(
                    found_qs,
                    FoundItemSerializer,
                    request,
                    status_label="FOUND",
                    date_field="found_date",
                    location_field="found_location",
                )
            )

        results.sort(key=lambda item: item["created_at"], reverse=True)
        return Response(results, status=status.HTTP_200_OK)


class DashboardStatsAPIView(APIView):
    """Return CampusFind dashboard counters and recent item reports."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        recent_lost = LostItem.objects.select_related("category", "reporter").all()[:10]
        recent_found = FoundItem.objects.select_related("category", "reporter").all()[:10]

        recent_items = _normalize_item_records(
            recent_lost,
            LostItemSerializer,
            request,
            status_label="LOST",
            date_field="lost_date",
            location_field="lost_location",
        ) + _normalize_item_records(
            recent_found,
            FoundItemSerializer,
            request,
            status_label="FOUND",
            date_field="found_date",
            location_field="found_location",
        )
        recent_items.sort(key=lambda item: item["created_at"], reverse=True)

        return Response(
            {
                "total_lost": LostItem.objects.count(),
                "total_found": FoundItem.objects.count(),
                "my_lost": LostItem.objects.filter(reporter=request.user).count(),
                "my_found": FoundItem.objects.filter(reporter=request.user).count(),
                "recent_items": recent_items[:10],
            },
            status=status.HTTP_200_OK,
        )
