"""URL patterns for account pages."""

from django.contrib.auth import views as auth_views
from django.urls import path
from django.urls import reverse_lazy

from . import views


app_name = "accounts"

urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page=reverse_lazy("accounts:login")), name="logout"),
    path("profile/", views.CurrentProfileView.as_view(), name="profile_detail"),
    path("profile/edit/", views.ProfileUpdateView.as_view(), name="profile_edit"),
    path("users/<str:username>/", views.ProfileDetailView.as_view(), name="profile"),
]
