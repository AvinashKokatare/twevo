"""URL patterns for tweet pages."""

from django.urls import path

from . import views


app_name = "tweets"

urlpatterns = [
    path("", views.TweetListView.as_view(), name="feed"),
    path("tweets/create/", views.TweetCreateView.as_view(), name="tweet_create"),
    path("tweets/<int:pk>/", views.TweetDetailView.as_view(), name="tweet_detail"),
    path("tweets/<int:pk>/edit/", views.TweetUpdateView.as_view(), name="tweet_edit"),
    path("tweets/<int:pk>/delete/", views.TweetDeleteView.as_view(), name="tweet_delete"),
    path("tweets/<int:pk>/like/", views.LikeToggleView.as_view(), name="like_toggle"),
    path("comments/<int:pk>/delete/", views.CommentDeleteView.as_view(), name="comment_delete"),
    path("users/<str:username>/follow/", views.FollowToggleView.as_view(), name="follow_toggle"),
]
