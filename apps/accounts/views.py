"""Views for account registration and profile management."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import CreateView, DetailView, UpdateView, View

from .forms import ProfileForm, RegistrationForm
from .models import Profile
from apps.tweets.models import Like


class RegisterView(CreateView):
    """Register a new user account."""

    form_class = RegistrationForm
    template_name = "accounts/register.html"

    def form_valid(self, form):
        """Log in the new account and open its profile."""
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, "Welcome to tweet-app!")
        return response

    def get_success_url(self):
        """Return to the current user's profile."""
        return reverse("accounts:profile_detail")


class CurrentProfileView(LoginRequiredMixin, View):
    """Redirect a signed-in user to their public profile."""

    def get(self, request, *args, **kwargs):
        """Redirect to the username-based profile page."""
        return redirect("accounts:profile", username=request.user.username)


class ProfileDetailView(DetailView):
    """Display a public user profile."""

    model = User
    template_name = "accounts/profile_detail.html"
    context_object_name = "profile_user"
    slug_field = "username"
    slug_url_kwarg = "username"

    def get_context_data(self, **kwargs):
        """Include the user's newest tweets on the profile page."""
        context = super().get_context_data(**kwargs)
        context["tweets"] = (
            self.object.tweets.select_related("user", "user__profile")
            .annotate(
                like_count=Count("likes", distinct=True),
                comment_count=Count("comments", distinct=True),
                liked_by_user=Exists(
                    Like.objects.filter(tweet=OuterRef("pk"), user=self.request.user)
                    if self.request.user.is_authenticated
                    else Like.objects.none()
                ),
            )
            .prefetch_related("comments")
        )
        context["follower_count"] = self.object.followers.count()
        context["following_count"] = self.object.following.count()
        if self.request.user.is_authenticated:
            context["is_following"] = self.object.followers.filter(
                follower=self.request.user
            ).exists()
        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Edit the signed-in user's profile."""

    model = Profile
    form_class = ProfileForm
    template_name = "accounts/profile_edit.html"

    def get_object(self, queryset=None):
        """Return the current user's profile."""
        return self.request.user.profile

    def get_success_url(self):
        """Return to the current user's public profile."""
        messages.success(self.request, "Profile updated.")
        return reverse("accounts:profile", kwargs={"username": self.request.user.username})
