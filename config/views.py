"""Custom error page handlers."""

from django.shortcuts import render


def not_found(request, exception):
    """Render a friendly 404 page."""
    return render(request, "404.html", status=404)


def server_error(request):
    """Render a friendly 500 page."""
    return render(request, "500.html", status=500)
