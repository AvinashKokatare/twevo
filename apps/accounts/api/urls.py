"""URL routes for account REST API endpoints."""

from django.urls import path

from .views import (
    FollowersListView,
    FollowToggleView,
    FollowingListView,
    LoginView,
    LogoutView,
    MeView,
    ProfileMeUpdateView,
    PublicUserDetailView,
    UserListView,
    RegisterView,
)


app_name = "accounts"

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("users/", UserListView.as_view(), name="user-list"),
    path("users/me/", ProfileMeUpdateView.as_view(), name="profile-me"),
    path(
        "users/<str:username>/follow/",
        FollowToggleView.as_view(),
        name="user-follow-toggle",
    ),
    path(
        "users/<str:username>/followers/",
        FollowersListView.as_view(),
        name="user-followers",
    ),
    path(
        "users/<str:username>/following/",
        FollowingListView.as_view(),
        name="user-following",
    ),
    path("users/<str:username>/", PublicUserDetailView.as_view(), name="user-detail"),
]
