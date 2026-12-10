"""Views for tweet feeds and tweet CRUD."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CommentForm, TweetForm
from .models import Comment, Follow, Like, Tweet


def tweet_queryset_for_user(user):
    """Build a tweet queryset with social counts and the viewer's like state."""
    return (
        Tweet.objects.select_related("user", "user__profile")
        .prefetch_related(Prefetch("comments", queryset=Comment.objects.select_related("user", "user__profile")))
        .annotate(
            like_count=Count("likes", distinct=True),
            comment_count=Count("comments", distinct=True),
            liked_by_user=Exists(
                Like.objects.filter(tweet=OuterRef("pk"), user=user)
            ),
        )
    )


class TweetListView(LoginRequiredMixin, ListView):
    """Display the paginated home tweet feed and optional search results."""

    model = Tweet
    template_name = "tweets/feed.html"
    context_object_name = "tweets"
    paginate_by = 10

    def get_queryset(self):
        """Return newest tweets, optionally filtered by text or username."""
        queryset = tweet_queryset_for_user(self.request.user).order_by("-created_at", "-pk")
        if self.request.GET.get("tab") == "following":
            following_ids = Follow.objects.filter(follower=self.request.user).values("following_id")
            queryset = queryset.filter(user_id__in=following_ids)
        query = self.request.GET.get("q", "").strip()
        if query:
            tag = query[1:] if query.startswith("#") else query
            queryset = queryset.filter(
                Q(text__icontains=query)
                | Q(text__icontains=f"#{tag}")
                | Q(user__username__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        """Expose the active search query to the template."""
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        context["active_tab"] = self.request.GET.get("tab", "for_you")
        return context


class TweetCreateView(LoginRequiredMixin, CreateView):
    """Create a tweet for the signed-in user."""

    model = Tweet
    form_class = TweetForm
    template_name = "tweets/tweet_form.html"

    def form_valid(self, form):
        """Attach the tweet to the current user."""
        form.instance.user = self.request.user
        messages.success(self.request, "Tweet posted.")
        return super().form_valid(form)

    def get_success_url(self):
        """Return to the home feed."""
        return reverse("tweets:feed")


class TweetDetailView(LoginRequiredMixin, DetailView):
    """Display one tweet."""

    model = Tweet
    template_name = "tweets/tweet_detail.html"
    context_object_name = "tweet"
    def get_queryset(self):
        """Attach social counts and comments to the detail queryset."""
        return tweet_queryset_for_user(self.request.user)

    def get_context_data(self, **kwargs):
        """Include a bound comment form."""
        context = super().get_context_data(**kwargs)
        context["comment_form"] = kwargs.get("comment_form") or CommentForm()
        return context

    def post(self, request, *args, **kwargs):
        """Create a comment for this tweet."""
        self.object = self.get_object()
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.user = request.user
            comment.tweet = self.object
            comment.save()
            messages.success(request, "Reply posted.")
            return redirect("tweets:tweet_detail", pk=self.object.pk)
        context = self.get_context_data(comment_form=form)
        return self.render_to_response(context)


class TweetOwnerMixin(UserPassesTestMixin):
    """Restrict an edit or delete view to the tweet owner."""

    def test_func(self):
        """Allow access only when the current user owns the tweet."""
        return self.get_object().user == self.request.user


class TweetUpdateView(LoginRequiredMixin, TweetOwnerMixin, UpdateView):
    """Edit a tweet owned by the signed-in user."""

    model = Tweet
    form_class = TweetForm
    template_name = "tweets/tweet_form.html"

    def form_valid(self, form):
        """Add an update confirmation."""
        messages.success(self.request, "Tweet updated.")
        return super().form_valid(form)

    def get_success_url(self):
        """Open the updated tweet."""
        return reverse("tweets:tweet_detail", kwargs={"pk": self.object.pk})


class TweetDeleteView(LoginRequiredMixin, TweetOwnerMixin, DeleteView):
    """Delete a tweet owned by the signed-in user."""

    model = Tweet
    template_name = "tweets/tweet_confirm_delete.html"
    success_url = reverse_lazy("tweets:feed")

    def form_valid(self, form):
        """Add a deletion confirmation."""
        messages.success(self.request, "Tweet deleted.")
        return super().form_valid(form)


class CommentOwnerMixin(UserPassesTestMixin):
    """Restrict comment deletion to the comment owner."""

    def test_func(self):
        """Allow deletion only for the signed-in comment owner."""
        return self.get_object().user == self.request.user


class CommentDeleteView(LoginRequiredMixin, CommentOwnerMixin, DeleteView):
    """Delete a comment owned by the signed-in user."""

    model = Comment
    template_name = "tweets/comment_confirm_delete.html"

    def get_success_url(self):
        """Return to the commented tweet."""
        return reverse("tweets:tweet_detail", kwargs={"pk": self.object.tweet_id})


class LikeToggleView(LoginRequiredMixin, View):
    """Toggle a like for a tweet and return JSON counts."""

    def post(self, request, pk):
        """Create or remove the viewer's like."""
        tweet = get_object_or_404(Tweet, pk=pk)
        like, created = Like.objects.get_or_create(user=request.user, tweet=tweet)
        if not created:
            like.delete()
            liked = False
        else:
            liked = True
        return JsonResponse(
            {
                "liked": liked,
                "like_count": tweet.likes.count(),
            }
        )


class FollowToggleView(LoginRequiredMixin, View):
    """Toggle following another profile."""

    def post(self, request, username):
        """Follow or unfollow the target user."""
        from django.contrib.auth.models import User

        target = get_object_or_404(User, username=username)
        if target == request.user:
            return JsonResponse({"error": "You cannot follow yourself."}, status=400)
        follow, created = Follow.objects.get_or_create(
            follower=request.user,
            following=target,
        )
        if not created:
            follow.delete()
            following = False
        else:
            following = True
        return JsonResponse(
            {
                "following": following,
                "follower_count": target.followers.count(),
            }
        )
