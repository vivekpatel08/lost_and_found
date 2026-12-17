"""URL routes for CampusFind REST API."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from api.views import (
    AllItemsAPIView,
    CategoryListAPIView,
    DashboardStatsAPIView,
    FoundItemViewSet,
    LoginAPIView,
    LogoutAPIView,
    LostItemViewSet,
    ProfileAPIView,
    RegisterAPIView,
    health_check,
)

router = DefaultRouter()
router.register("lost-items", LostItemViewSet, basename="lost-item")
router.register("found-items", FoundItemViewSet, basename="found-item")

urlpatterns = [
    path("health/", health_check, name="api-health"),
    path("auth/register/", RegisterAPIView.as_view(), name="api-register"),
    path("auth/login/", LoginAPIView.as_view(), name="api-login"),
    path("auth/logout/", LogoutAPIView.as_view(), name="api-logout"),
    path("auth/me/", ProfileAPIView.as_view(), name="api-profile"),
    path("categories/", CategoryListAPIView.as_view(), name="api-categories"),
    path("dashboard/", DashboardStatsAPIView.as_view(), name="api-dashboard"),
    path("items/", AllItemsAPIView.as_view(), name="api-all-items"),
    path("", include(router.urls)),
]
