"""Permissions for tweet REST API endpoints."""

from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsOwnerOrReadOnly(BasePermission):
    """Allow reads for everyone and writes only for the object owner."""

    def has_object_permission(self, request, view, obj):
        """Grant update and delete permission only to the owner."""
        if request.method in SAFE_METHODS:
            return True
        return obj.user == request.user
