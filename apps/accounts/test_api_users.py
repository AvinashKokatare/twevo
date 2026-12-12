"""Tests for the Phase 2 users and profiles REST API."""

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from apps.tweets.models import Follow, Tweet


class PublicUserApiTests(APITestCase):
    """Verify public profile reads and owner-only profile updates."""

    def setUp(self):
        """Create owners and a following relationship."""
        self.owner = User.objects.create_user(
            username="owner",
            email="owner-private@example.com",
            password="StrongPass!123",
        )
        self.owner.profile.bio = "Owner bio"
        self.owner.profile.save()
        self.viewer = User.objects.create_user(
            username="viewer",
            email="viewer-private@example.com",
            password="StrongPass!123",
        )
        Follow.objects.create(follower=self.viewer, following=self.owner)
        Tweet.objects.create(user=self.owner, text="Public post")

    def test_public_profile_works_and_hides_private_fields(self):
        """Public profile exposes only public fields and counts."""
        response = self.client.get("/api/v1/users/owner/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "owner")
        self.assertEqual(response.data["bio"], "Owner bio")
        self.assertEqual(response.data["follower_count"], 1)
        self.assertEqual(response.data["following_count"], 0)
        self.assertEqual(response.data["post_count"], 1)
        self.assertFalse(response.data["is_following"])
        self.assertNotIn("email", response.data)
        self.assertNotIn("password", response.data)
        self.assertNotIn("is_staff", response.data)

    def test_public_profile_search_and_pagination(self):
        """The user list is paginated and searchable by username."""
        response = self.client.get("/api/v1/users/", {"search": "view"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["username"], "viewer")

    def test_viewer_is_following_owner_is_reported(self):
        """is_following is based on request.user."""
        token, _ = Token.objects.get_or_create(user=self.viewer)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.get("/api/v1/users/owner/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["is_following"])

    def test_profile_update_requires_authentication(self):
        """Anonymous profile updates are rejected."""
        response = self.client.patch(
            "/api/v1/users/me/",
            {"bio": "Changed"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_owner_can_update_bio_and_private_fields_are_not_changed(self):
        """Only the authenticated user's profile fields are updated."""
        token, _ = Token.objects.get_or_create(user=self.owner)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.patch(
            "/api/v1/users/me/",
            {"bio": "Updated bio", "email": "hijacked@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.owner.profile.refresh_from_db()
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.profile.bio, "Updated bio")
        self.assertEqual(self.owner.email, "owner-private@example.com")
