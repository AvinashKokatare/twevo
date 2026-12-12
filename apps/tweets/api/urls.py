"""URL routes for tweet REST API endpoints."""

from django.urls import path

from .views import (
    CommentDetailView,
    TweetCommentListCreateView,
    TweetDetailView,
    TweetLikeToggleView,
    TweetListCreateView,
)


app_name = "tweets"

urlpatterns = [
    path("tweets/", TweetListCreateView.as_view(), name="tweet-list"),
    path("tweets/<int:pk>/", TweetDetailView.as_view(), name="tweet-detail"),
    path(
        "tweets/<int:pk>/comments/",
        TweetCommentListCreateView.as_view(),
        name="tweet-comment-list",
    ),
    path(
        "comments/<int:pk>/",
        CommentDetailView.as_view(),
        name="comment-detail",
    ),
    path(
        "tweets/<int:pk>/like/",
        TweetLikeToggleView.as_view(),
        name="tweet-like-toggle",
    ),
]
