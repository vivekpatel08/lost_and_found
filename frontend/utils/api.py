"""HTTP client helpers for communicating with the CampusFind Django REST API."""
import os
from typing import Any

import requests

API_BASE_URL = os.getenv("CAMPUSFIND_API_URL", "http://127.0.0.1:8000/api").rstrip("/")
REQUEST_TIMEOUT_SECONDS = 15

ITEM_ENDPOINTS = {
    "lost": "lost-items",
    "found": "found-items",
}


def _request(
    method: str,
    endpoint: str,
    *,
    token: str | None = None,
    json_data: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    files: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute an HTTP request against the Django REST API with uniform error handling."""
    url = f"{API_BASE_URL}/{endpoint.lstrip('/')}"
    headers: dict[str, str] = {}
    if token:
        headers["Authorization"] = f"Token {token}"

    try:
        response = requests.request(
            method=method.upper(),
            url=url,
            headers=headers,
            json=json_data,
            data=data,
            files=files,
            params=params,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        return {
            "ok": False,
            "status_code": None,
            "data": {"detail": f"Cannot reach backend API at {url}: {exc}"},
        }

    if response.status_code == 204:
        return {"ok": True, "status_code": 204, "data": {}}

    try:
        payload = response.json()
    except ValueError:
        return {
            "ok": False,
            "status_code": response.status_code,
            "data": {"detail": f"Backend returned non-JSON response (HTTP {response.status_code})."},
        }

    return {
        "ok": 200 <= response.status_code < 300,
        "status_code": response.status_code,
        "data": payload,
    }


def _build_image_files(image_file: Any) -> dict[str, Any] | None:
    """Convert a Streamlit UploadedFile into a requests multipart files dict."""
    if image_file is None:
        return None
    mime_type = getattr(image_file, "type", None) or "application/octet-stream"
    return {"image": (image_file.name, image_file.getvalue(), mime_type)}


def _item_endpoint(item_type: str) -> str:
    """Resolve item_type ('lost' or 'found') to its DRF API endpoint."""
    key = item_type.lower()
    if key not in ITEM_ENDPOINTS:
        raise ValueError(f"Unsupported item_type: {item_type}")
    return ITEM_ENDPOINTS[key]


def extract_error_message(data: Any, fallback: str = "Something went wrong.") -> str:
    """Format DRF validation or API error payloads into a clean user-facing message."""
    if isinstance(data, str):
        return data
    if isinstance(data, list):
        return "; ".join(str(item) for item in data) if data else fallback
    if not isinstance(data, dict):
        return fallback

    if "detail" in data:
        return str(data["detail"])

    messages: list[str] = []
    for field, value in data.items():
        label = "Error" if field == "non_field_errors" else field.replace("_", " ").title()
        if isinstance(value, list):
            joined = ", ".join(str(v) for v in value)
            messages.append(f"{label}: {joined}")
        else:
            messages.append(f"{label}: {value}")
    return " | ".join(messages) if messages else fallback


def check_backend_health() -> dict[str, Any]:
    """Call Django /api/health/ endpoint and return normalized status details."""
    result = _request("GET", "health/")
    if result["ok"] and result["data"].get("status") != "ok":
        result["ok"] = False
    return result


def api_register(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    contact_number: str = "",
) -> dict[str, Any]:
    """Register a new student account via Django REST API."""
    return _request(
        "POST",
        "auth/register/",
        json_data={
            "full_name": full_name,
            "email": email,
            "contact_number": contact_number,
            "password": password,
            "confirm_password": confirm_password,
        },
    )


def api_login(email: str, password: str) -> dict[str, Any]:
    """Authenticate an existing student and obtain an API token."""
    return _request(
        "POST",
        "auth/login/",
        json_data={"email": email, "password": password},
    )


def api_logout(token: str) -> dict[str, Any]:
    """Invalidate the active student API token on the backend."""
    return _request("POST", "auth/logout/", token=token)


def api_get_profile(token: str) -> dict[str, Any]:
    """Fetch the authenticated student's profile from the backend."""
    return _request("GET", "auth/me/", token=token)


def api_get_categories(token: str) -> dict[str, Any]:
    """Fetch available campus item categories."""
    return _request("GET", "categories/", token=token)


def api_list_items(
    token: str,
    item_type: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """List lost or found item reports with optional search/filter query parameters."""
    return _request("GET", f"{_item_endpoint(item_type)}/", token=token, params=params)


def api_create_item(
    token: str,
    item_type: str,
    payload: dict[str, Any],
    image_file: Any = None,
) -> dict[str, Any]:
    """Create a lost or found item report with optional image upload."""
    return _request(
        "POST",
        f"{_item_endpoint(item_type)}/",
        token=token,
        data=payload,
        files=_build_image_files(image_file),
    )


def api_update_item(
    token: str,
    item_type: str,
    item_id: int,
    payload: dict[str, Any],
    image_file: Any = None,
) -> dict[str, Any]:
    """Update an existing lost or found item report owned by the current student."""
    return _request(
        "PATCH",
        f"{_item_endpoint(item_type)}/{item_id}/",
        token=token,
        data=payload,
        files=_build_image_files(image_file),
    )


def api_delete_item(token: str, item_type: str, item_id: int) -> dict[str, Any]:
    """Delete a lost or found item report owned by the current student."""
    return _request("DELETE", f"{_item_endpoint(item_type)}/{item_id}/", token=token)


def api_get_dashboard(token: str) -> dict[str, Any]:
    """Fetch dashboard counts and recent lost/found reports."""
    return _request("GET", "dashboard/", token=token)


def api_get_all_items(token: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Fetch unified lost and found reports with search and filter parameters."""
    return _request("GET", "items/", token=token, params=params)
