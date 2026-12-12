"""Tests for the Phase 4 comment, like, and follow REST API."""

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from apps.tweets.models import Comment, Follow, Like, Tweet


class TweetSocialApiTests(APITestCase):
    """Verify comments, likes, follows, and ownership rules."""

    def setUp(self):
        """Create users and a reusable tweet."""
        self.owner = User.objects.create_user(
            username="owner",
            password="StrongPass!123",
        )
        self.other = User.objects.create_user(
            username="other",
            password="StrongPass!123",
        )
        self.tweet = Tweet.objects.create(user=self.owner, text="Social post")

    def authenticate(self, user):
        """Attach a token for an API client."""
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_comment_create_list_and_owner_delete(self):
        """Comments are created for request.user and only owners delete them."""
        self.authenticate(self.other)
        create_response = self.client.post(
            f"/api/v1/tweets/{self.tweet.pk}/comments/",
            {"text": "A reply", "user": self.owner.pk},
            format="json",
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        comment = Comment.objects.get(pk=create_response.data["id"])
        self.assertEqual(comment.user, self.other)
        self.assertEqual(comment.tweet, self.tweet)

        list_response = self.client.get(
            f"/api/v1/tweets/{self.tweet.pk}/comments/"
        )
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)

        delete_response = self.client.delete(
            f"/api/v1/comments/{comment.pk}/"
        )
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)

    def test_comment_delete_by_another_user_is_forbidden(self):
        """The comment owner is enforced server-side."""
        comment = Comment.objects.create(
            user=self.owner,
            tweet=self.tweet,
            text="Owner comment",
        )
        self.authenticate(self.other)
        response = self.client.delete(f"/api/v1/comments/{comment.pk}/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

    def test_like_toggle_is_idempotent_and_updates_count(self):
        """Repeated like requests toggle once without duplicate rows."""
        self.authenticate(self.other)
        url = f"/api/v1/tweets/{self.tweet.pk}/like/"

        liked_response = self.client.post(url)
        self.assertEqual(liked_response.status_code, status.HTTP_200_OK)
        self.assertTrue(liked_response.data["liked"])
        self.assertEqual(liked_response.data["like_count"], 1)
        self.assertEqual(
            Like.objects.filter(user=self.other, tweet=self.tweet).count(),
            1,
        )

        unliked_response = self.client.post(url)
        self.assertFalse(unliked_response.data["liked"])
        self.assertEqual(unliked_response.data["like_count"], 0)

    def test_follow_toggle_is_idempotent_and_rejects_self_follow(self):
        """Follow toggling changes counts and rejects self-follow."""
        self.authenticate(self.other)
        url = "/api/v1/users/owner/follow/"

        follow_response = self.client.post(url)
        self.assertTrue(follow_response.data["following"])
        self.assertEqual(follow_response.data["follower_count"], 1)
        self.assertTrue(
            Follow.objects.filter(follower=self.other, following=self.owner).exists()
        )

        unfollow_response = self.client.post(url)
        self.assertFalse(unfollow_response.data["following"])
        self.assertEqual(unfollow_response.data["follower_count"], 0)

        self_follow_response = self.client.post(
            "/api/v1/users/other/follow/"
        )
        self.assertEqual(
            self_follow_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_followers_and_following_lists_are_paginated(self):
        """Follower and following endpoints return paginated public users."""
        Follow.objects.create(follower=self.other, following=self.owner)

        followers_response = self.client.get(
            "/api/v1/users/owner/followers/"
        )
        self.assertEqual(followers_response.status_code, status.HTTP_200_OK)
        self.assertEqual(followers_response.data["count"], 1)
        self.assertEqual(
            followers_response.data["results"][0]["username"],
            "other",
        )

        following_response = self.client.get(
            "/api/v1/users/other/following/"
        )
        self.assertEqual(following_response.status_code, status.HTTP_200_OK)
        self.assertEqual(following_response.data["count"], 1)
        self.assertEqual(
            following_response.data["results"][0]["username"],
            "owner",
        )
