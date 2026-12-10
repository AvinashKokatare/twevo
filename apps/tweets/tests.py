"""Tests for tweet CRUD, permissions, and search."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Comment, Follow, Like, Tweet


class TweetTests(TestCase):
    """Verify core tweet behavior."""

    def setUp(self):
        """Create owners and a non-owner for permission tests."""
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="StrongPass!123",
        )
        self.other = User.objects.create_user(
            username="other",
            email="other@example.com",
            password="StrongPass!123",
        )
        self.tweet = Tweet.objects.create(user=self.owner, text="Hello tweet-app")

    def test_tweet_model_fields_and_ordering(self):
        """A tweet stores text and is ordered newest first."""
        older = Tweet.objects.create(user=self.owner, text="Older")
        newer = Tweet.objects.create(user=self.owner, text="Newer")
        with self.subTest("newest tweet is first"):
            self.assertEqual(Tweet.objects.first(), newer)
        self.assertEqual(str(self.tweet), "Hello tweet-app")
        self.assertTrue(older.pk)

    def test_logged_out_feed_redirects_to_login(self):
        """The protected home feed redirects anonymous users."""
        response = self.client.get(reverse("tweets:feed"))
        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('tweets:feed')}",
            fetch_redirect_response=False,
        )

    def test_create_edit_and_delete(self):
        """The owner can complete the full CRUD flow."""
        self.client.login(username="owner", password="StrongPass!123")

        create_response = self.client.post(
            reverse("tweets:tweet_create"),
            {"text": "Created by owner"},
        )
        created = Tweet.objects.get(text="Created by owner")
        self.assertRedirects(create_response, reverse("tweets:feed"), fetch_redirect_response=False)

        edit_response = self.client.post(
            reverse("tweets:tweet_edit", kwargs={"pk": created.pk}),
            {"text": "Updated by owner"},
        )
        created.refresh_from_db()
        self.assertEqual(created.text, "Updated by owner")
        self.assertRedirects(
            edit_response,
            reverse("tweets:tweet_detail", kwargs={"pk": created.pk}),
            fetch_redirect_response=False,
        )

        delete_response = self.client.post(
            reverse("tweets:tweet_delete", kwargs={"pk": created.pk})
        )
        self.assertFalse(Tweet.objects.filter(pk=created.pk).exists())
        self.assertRedirects(delete_response, reverse("tweets:feed"), fetch_redirect_response=False)

    def test_non_owner_cannot_edit_or_delete(self):
        """Non-owners receive 403 for edit and delete views."""
        self.client.login(username="other", password="StrongPass!123")
        edit_response = self.client.post(
            reverse("tweets:tweet_edit", kwargs={"pk": self.tweet.pk}),
            {
                "text": "Stolen edit",
                "user": self.owner.pk,
                "user_id": self.owner.pk,
            },
        )
        delete_response = self.client.post(
            reverse("tweets:tweet_delete", kwargs={"pk": self.tweet.pk}),
            {"user": self.owner.pk, "user_id": self.owner.pk},
        )
        self.assertEqual(edit_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 403)
        self.tweet.refresh_from_db()
        self.assertEqual(self.tweet.text, "Hello tweet-app")

    def test_search_matches_text_and_username(self):
        """Search filters by tweet text or username."""
        Tweet.objects.create(user=self.other, text="A unique Django post")
        self.client.login(username="owner", password="StrongPass!123")

        text_response = self.client.get(reverse("tweets:feed"), {"q": "Django"})
        self.assertContains(text_response, "A unique Django post")

        username_response = self.client.get(reverse("tweets:feed"), {"q": "other"})
        self.assertContains(username_response, "@other")

    def test_feed_is_paginated_at_ten_tweets(self):
        """The home feed uses ten tweets per page."""
        Tweet.objects.bulk_create(
            [Tweet(user=self.owner, text=f"Tweet {number}") for number in range(12)]
        )
        self.client.login(username="owner", password="StrongPass!123")
        response = self.client.get(reverse("tweets:feed"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["is_paginated"])
        self.assertEqual(len(response.context["tweets"]), 10)

    def test_like_toggle_and_unique_like(self):
        """A like toggles through the JSON endpoint without duplicates."""
        self.client.login(username="owner", password="StrongPass!123")
        url = reverse("tweets:like_toggle", kwargs={"pk": self.tweet.pk})
        response = self.client.post(
            url,
            {"user": self.other.pk, "user_id": self.other.pk},
        )
        self.assertTrue(response.json()["liked"])
        self.assertEqual(response.json()["like_count"], 1)
        self.assertEqual(Like.objects.filter(user=self.owner, tweet=self.tweet).count(), 1)
        self.assertFalse(Like.objects.filter(user=self.other, tweet=self.tweet).exists())

        response = self.client.post(url)
        self.assertFalse(response.json()["liked"])
        self.assertEqual(response.json()["like_count"], 0)

    def test_comment_creation_and_owner_delete(self):
        """A user can comment and the comment owner can delete it."""
        self.client.login(username="other", password="StrongPass!123")
        response = self.client.post(
            reverse("tweets:tweet_detail", kwargs={"pk": self.tweet.pk}),
            {"text": "A useful reply"},
        )
        comment = Comment.objects.get(text="A useful reply")
        self.assertRedirects(
            response,
            reverse("tweets:tweet_detail", kwargs={"pk": self.tweet.pk}),
            fetch_redirect_response=False,
        )

        delete_response = self.client.post(
            reverse("tweets:comment_delete", kwargs={"pk": comment.pk})
        )
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())

    def test_non_owner_cannot_delete_another_users_comment(self):
        """A submitted user ID cannot authorize deletion of another user's comment."""
        comment = Comment.objects.create(
            user=self.owner,
            tweet=self.tweet,
            text="Owner's comment",
        )
        self.client.login(username="other", password="StrongPass!123")

        response = self.client.post(
            reverse("tweets:comment_delete", kwargs={"pk": comment.pk}),
            {"user": self.owner.pk, "user_id": self.owner.pk},
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

    def test_follow_rules_and_toggle(self):
        """Users can follow another user but cannot follow themselves."""
        spoofed = User.objects.create_user(username="spoofed", password="StrongPass!123")
        self.client.login(username="owner", password="StrongPass!123")
        url = reverse("tweets:follow_toggle", kwargs={"username": "other"})
        response = self.client.post(
            url,
            {"follower": spoofed.pk, "follower_id": spoofed.pk},
        )
        self.assertTrue(response.json()["following"])
        self.assertTrue(Follow.objects.filter(follower=self.owner, following=self.other).exists())
        self.assertFalse(Follow.objects.filter(follower=spoofed, following=self.other).exists())

        response = self.client.post(url)
        self.assertFalse(response.json()["following"])
        self.assertFalse(Follow.objects.filter(follower=self.owner, following=self.other).exists())

        self_response = self.client.post(
            reverse("tweets:follow_toggle", kwargs={"username": "owner"})
        )
        self.assertEqual(self_response.status_code, 400)

    def test_following_feed_only_contains_followed_users(self):
        """The Following tab excludes tweets from unfollowed users."""
        self.client.login(username="owner", password="StrongPass!123")
        Tweet.objects.create(user=self.other, text="Followed tweet")
        Tweet.objects.create(user=self.owner, text="My tweet")
        Follow.objects.create(follower=self.owner, following=self.other)

        response = self.client.get(reverse("tweets:feed"), {"tab": "following"})
        texts = [tweet.text for tweet in response.context["tweets"]]
        self.assertIn("Followed tweet", texts)
        self.assertNotIn("My tweet", texts)

    def test_hashtag_search(self):
        """A hashtag query filters matching tweet text."""
        Tweet.objects.create(user=self.owner, text="Learning #django today")
        self.client.login(username="owner", password="StrongPass!123")
        response = self.client.get(reverse("tweets:feed"), {"q": "#django"})
        self.assertContains(response, "Learning")
        self.assertContains(response, "django")
