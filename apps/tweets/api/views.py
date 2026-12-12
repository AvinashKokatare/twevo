"""Views for tweet REST API endpoints."""

from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema

from apps.tweets.models import Comment, Follow, Like, Tweet
from .permissions import IsOwnerOrReadOnly
from .serializers import CommentSerializer, TweetSerializer


class TweetViewMixin:
    """Provide an optimized tweet queryset shared by list and detail views."""

    def get_tweet_queryset(self):
        """Use joins, prefetching, and annotations to avoid N+1 queries."""
        queryset = (
            Tweet.objects.select_related("user", "user__profile")
            .prefetch_related(
                Prefetch(
                    "comments",
                    queryset=Comment.objects.select_related("user", "user__profile"),
                )
            )
            .annotate(
                like_count=Count("likes", distinct=True),
                comment_count=Count("comments", distinct=True),
            )
        )
        request = getattr(self, "request", None)
        if request and request.user.is_authenticated:
            queryset = queryset.annotate(
                liked_by_me=Exists(
                    Like.objects.filter(tweet=OuterRef("pk"), user=request.user)
                )
            )
        else:
            queryset = queryset.annotate(
                liked_by_me=Exists(Like.objects.none())
            )
        return queryset


@extend_schema(
    tags=["Tweets"],
    summary="List or create tweets",
    description="List paginated tweets with optional author, text, hashtag, and following filters, or create a tweet.",
)
class TweetListCreateView(TweetViewMixin, ListCreateAPIView):
    """List or create tweets."""

    serializer_class = TweetSerializer

    def get_queryset(self):
        """Apply newest-first ordering and API query filters."""
        queryset = self.get_tweet_queryset()
        author = self.request.query_params.get("author", "").strip()
        search = self.request.query_params.get("search", "").strip()
        hashtag = self.request.query_params.get("hashtag", "").strip()
        feed = self.request.query_params.get("feed", "").strip()

        if author:
            queryset = queryset.filter(user__username=author)
        if search:
            queryset = queryset.filter(text__icontains=search)
        if hashtag:
            tag = hashtag[1:] if hashtag.startswith("#") else hashtag
            queryset = queryset.filter(
                Q(text__icontains=f"#{tag}")
            )
        if feed == "following" and self.request.user.is_authenticated:
            following_ids = Follow.objects.filter(
                follower=self.request.user
            ).values("following_id")
            queryset = queryset.filter(user_id__in=following_ids)

        return queryset.order_by("-created_at", "-pk")


@extend_schema(
    tags=["Tweets"],
    summary="Retrieve, update, or delete a tweet",
    description="Read a tweet publicly; update or delete only when you own it.",
)
class TweetDetailView(TweetViewMixin, RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete one tweet owned by request.user."""

    serializer_class = TweetSerializer
    permission_classes = (IsOwnerOrReadOnly,)

    def get_queryset(self):
        """Return the optimized tweet queryset."""
        return self.get_tweet_queryset()


@extend_schema(
    tags=["Comments"],
    summary="List or create tweet comments",
    description="List comments for a tweet or create a comment as request.user.",
)
class TweetCommentListCreateView(ListCreateAPIView):
    """List or create comments for one tweet."""

    serializer_class = CommentSerializer

    def get_tweet(self):
        """Resolve the parent tweet once for each request."""
        return get_object_or_404(Tweet, pk=self.kwargs["pk"])

    def get_queryset(self):
        """Return comments newest? with optimized author data."""
        return (
            Comment.objects.filter(tweet=self.get_tweet())
            .select_related("user", "user__profile")
            .order_by("created_at")
        )

    def get_serializer_context(self):
        """Include the parent tweet for comment creation."""
        context = super().get_serializer_context()
        context["tweet"] = self.get_tweet()
        return context


@extend_schema(
    tags=["Comments"],
    summary="Delete a comment",
    description="Delete a comment only when request.user owns it.",
)
class CommentDetailView(RetrieveUpdateDestroyAPIView):
    """Delete a comment owned by the authenticated requester."""

    queryset = Comment.objects.select_related("tweet", "user", "user__profile")
    serializer_class = CommentSerializer
    permission_classes = (IsOwnerOrReadOnly,)
    http_method_names = ("delete", "get", "options")


@extend_schema(
    tags=["Likes"],
    summary="Toggle a tweet like",
    description="Create or remove request.user's like and return the updated count.",
    request=None,
    responses={
        200: OpenApiResponse(description="Updated liked state and like count."),
        401: OpenApiResponse(description="Authentication required."),
    },
)
class TweetLikeToggleView(APIView):
    """Toggle the authenticated user's like for a tweet."""

    permission_classes = (IsAuthenticated,)

    def post(self, request, pk):
        """Create or remove the like and return the updated count."""
        tweet = get_object_or_404(Tweet, pk=pk)
        like, created = Like.objects.get_or_create(
            user=request.user,
            tweet=tweet,
        )
        if not created:
            like.delete()
            liked = False
        else:
            liked = True
        return Response(
            {
                "liked": liked,
                "like_count": tweet.likes.count(),
            }
        )
