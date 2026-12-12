"""Tests for the Phase 1 account REST API."""

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


class AuthenticationApiTests(APITestCase):
    """Verify registration and token authentication behavior."""

    def setUp(self):
        """Create a reusable account."""
        self.user = User.objects.create_user(
            username="demo",
            email="demo@example.com",
            password="StrongPass!123",
        )

    def test_register_creates_user_profile_and_token(self):
        """Registration creates a profile-backed account and token."""
        response = self.client.post(
            "/api/v1/auth/register/",
            {"username": "alice", "email": "alice@example.com", "password": "StrongPass!456"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="alice").exists())
        self.assertIn("token", response.data)

    def test_login_returns_token(self):
        """Valid credentials return a token."""
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": "demo", "password": "StrongPass!123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)

    def test_wrong_password_is_rejected(self):
        """An invalid password does not authenticate."""
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": "demo", "password": "wrong-password"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_deletes_token(self):
        """Logout invalidates the authenticated token."""
        token, _ = Token.objects.get_or_create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.post("/api/v1/auth/logout/", format="json")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Token.objects.filter(user=self.user).exists())

    def test_me_requires_token(self):
        """The current-user endpoint rejects anonymous requests."""
        response = self.client.get("/api/v1/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_current_user_with_token(self):
        """The current-user endpoint uses request.user."""
        token, _ = Token.objects.get_or_create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.get("/api/v1/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "demo")
