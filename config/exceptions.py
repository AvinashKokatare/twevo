"""Consistent REST API exception responses."""

from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    """Normalize DRF errors to a stable detail or field error format."""
    response = exception_handler(exc, context)
    if response is None:
        return response

    if isinstance(response.data, dict) and "detail" in response.data:
        return response

    response.data = {
        "detail": "Invalid request.",
        "fields": response.data,
    }
    return response
