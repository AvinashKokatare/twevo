"""Tests for the Phase 3 tweet REST API."""

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from apps.tweets.models import Follow, Tweet


class TweetApiTests(APITestCase):
    """Verify tweet creation, listing, filtering, and ownership."""

    def setUp(self):
        """Create owners and a reusable tweet."""
        self.owner = User.objects.create_user(
            username="owner",
            password="StrongPass!123",
        )
        self.other = User.objects.create_user(
            username="other",
            password="StrongPass!123",
        )
        self.tweet = Tweet.objects.create(user=self.owner, text="Hello #django")

    def authenticate(self, user):
        """Attach a token for an API client."""
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_create_sets_request_user(self):
        """A tweet author comes from request.user."""
        self.authenticate(self.owner)
        response = self.client.post(
            "/api/v1/tweets/",
            {"text": "Created by owner", "author": "other"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        tweet = Tweet.objects.get(pk=response.data["id"])
        self.assertEqual(tweet.user, self.owner)
        self.assertEqual(response.data["author"]["username"], "owner")

    def test_list_is_paginated_and_newest_first(self):
        """The tweet list uses pagination and newest-first ordering."""
        Tweet.objects.create(user=self.owner, text="Newer tweet")
        response = self.client.get("/api/v1/tweets/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("results", response.data)
        self.assertEqual(response.data["results"][0]["text"], "Newer tweet")

    def test_author_search_and_hashtag_filters(self):
        """Author, search, and hashtag query parameters filter results."""
        Tweet.objects.create(user=self.other, text="A django search result")
        author_response = self.client.get("/api/v1/tweets/", {"author": "other"})
        self.assertEqual(author_response.status_code, status.HTTP_200_OK)
        self.assertEqual(author_response.data["count"], 1)

        search_response = self.client.get("/api/v1/tweets/", {"search": "search"})
        self.assertEqual(search_response.status_code, status.HTTP_200_OK)
        self.assertEqual(search_response.data["count"], 1)

        hashtag_response = self.client.get("/api/v1/tweets/", {"hashtag": "django"})
        self.assertEqual(hashtag_response.status_code, status.HTTP_200_OK)
        self.assertEqual(hashtag_response.data["count"], 1)

    def test_following_feed_filter(self):
        """The following feed contains only tweets by followed users."""
        Follow.objects.create(follower=self.owner, following=self.other)
        Tweet.objects.create(user=self.other, text="Following")
        self.authenticate(self.owner)
        response = self.client.get("/api/v1/tweets/", {"feed": "following"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        texts = [tweet["text"] for tweet in response.data["results"]]
        self.assertIn("Following", texts)
        self.assertNotIn("Hello #django", texts)

    def test_owner_can_edit_and_delete(self):
        """The owner can PATCH, PUT, and DELETE a tweet."""
        self.authenticate(self.owner)
        patch_response = self.client.patch(
            f"/api/v1/tweets/{self.tweet.pk}/",
            {"text": "Patched"},
            format="json",
        )
        self.assertEqual(patch_response.status_code, status.HTTP_200_OK)

        put_response = self.client.put(
            f"/api/v1/tweets/{self.tweet.pk}/",
            {"text": "Updated"},
            format="json",
        )
        self.assertEqual(put_response.status_code, status.HTTP_200_OK)

        delete_response = self.client.delete(
            f"/api/v1/tweets/{self.tweet.pk}/"
        )
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Tweet.objects.filter(pk=self.tweet.pk).exists())

    def test_another_user_gets_403(self):
        """A non-owner cannot edit or delete a tweet."""
        self.authenticate(self.other)
        patch_response = self.client.patch(
            f"/api/v1/tweets/{self.tweet.pk}/",
            {"text": "Stolen"},
            format="json",
        )
        delete_response = self.client.delete(
            f"/api/v1/tweets/{self.tweet.pk}/"
        )
        self.assertEqual(patch_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(delete_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_write_is_401(self):
        """Anonymous create and mutate requests require authentication."""
        create_response = self.client.post(
            "/api/v1/tweets/",
            {"text": "Anonymous"},
            format="json",
        )
        delete_response = self.client.delete(
            f"/api/v1/tweets/{self.tweet.pk}/"
        )
        self.assertEqual(create_response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(delete_response.status_code, status.HTTP_401_UNAUTHORIZED)
