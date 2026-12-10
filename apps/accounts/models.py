"""Models for user account profiles."""

from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    """Store optional public profile information for a user."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    avatar = models.ImageField(upload_to="avatars/", default="avatars/default.png", blank=True)
    bio = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return a readable profile name."""
        return f"{self.user.username}'s profile"
