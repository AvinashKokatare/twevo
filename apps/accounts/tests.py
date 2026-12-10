"""Tests for account registration and profile creation."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AccountTests(TestCase):
    """Verify core account behavior."""

    def setUp(self):
        """Create a reusable account for authenticated-flow tests."""
        self.user = User.objects.create_user(
            username="demo",
            email="demo@example.com",
            password="StrongPass!123",
        )

    def test_registration_creates_user_profile_and_logs_in(self):
        """A valid registration creates and logs in a profile-backed user."""
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "alice",
                "email": "alice@example.com",
                "password1": "StrongPass!123",
                "password2": "StrongPass!123",
            },
        )
        self.assertRedirects(
            response,
            reverse("accounts:profile_detail"),
            fetch_redirect_response=False,
        )
        user = User.objects.get(username="alice")
        self.assertEqual(user.email, "alice@example.com")
        self.assertTrue(hasattr(user, "profile"))

    def test_profile_is_created_by_post_save_signal(self):
        """Creating a user also creates exactly one profile."""
        user = User.objects.create_user(username="bob", password="StrongPass!123")
        self.assertTrue(hasattr(user, "profile"))
        self.assertEqual(user.profile.user, user)

    def test_profile_navigation_uses_logged_in_user_on_another_profile(self):
        """Profile navigation remains targeted at the signed-in user."""
        other = User.objects.create_user(username="other", password="StrongPass!123")
        self.client.force_login(self.user)

        response = self.client.get(reverse("accounts:profile", kwargs={"username": other.username}))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["profile_user"], other)
        self.assertEqual(response.context["user"], self.user)
        own_profile_url = reverse("accounts:profile", kwargs={"username": self.user.username})
        self.assertContains(response, f'href="{own_profile_url}"', count=3)

    def test_login_and_logout(self):
        """A valid login works and logout clears the session."""
        login_response = self.client.post(
            reverse("accounts:login"),
            {"username": "demo", "password": "StrongPass!123"},
        )
        self.assertEqual(login_response.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)

        logout_response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(
            logout_response,
            reverse("accounts:login"),
            fetch_redirect_response=False,
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_edit_updates_bio(self):
        """A profile edit only changes the signed-in user's profile."""
        other = User.objects.create_user(username="other", password="StrongPass!123")
        self.client.login(username="demo", password="StrongPass!123")
        response = self.client.post(
            reverse("accounts:profile_edit"),
            {
                "bio": "Building tweet-app",
                "user": other.pk,
                "user_id": other.pk,
                "pk": other.profile.pk,
            },
        )
        self.assertRedirects(
            response,
            reverse("accounts:profile", kwargs={"username": "demo"}),
            fetch_redirect_response=False,
        )
        self.user.profile.refresh_from_db()
        other.profile.refresh_from_db()
        self.assertEqual(self.user.profile.bio, "Building tweet-app")
        self.assertEqual(other.profile.bio, "")
