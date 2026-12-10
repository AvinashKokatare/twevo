from django.contrib import admin

from .models import Comment, Follow, Like, Tweet


@admin.register(Tweet)
class TweetAdmin(admin.ModelAdmin):
    """Admin configuration for tweets."""

    list_display = ("user", "text", "created_at", "updated_at")
    search_fields = ("text", "user__username")
    list_filter = ("created_at", "updated_at")
    list_select_related = ("user",)
    ordering = ("-created_at", "-pk")


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    """Admin configuration for likes."""

    list_display = ("user", "tweet", "created_at")
    search_fields = ("user__username", "tweet__text")
    list_filter = ("created_at",)
    list_select_related = ("user", "tweet")
    ordering = ("-created_at",)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Admin configuration for comments."""

    list_display = ("user", "tweet", "text", "created_at")
    search_fields = ("user__username", "tweet__text", "text")
    list_filter = ("created_at",)
    list_select_related = ("user", "tweet")
    ordering = ("-created_at",)


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    """Admin configuration for follows."""

    list_display = ("follower", "following", "created_at")
    search_fields = ("follower__username", "following__username")
    list_filter = ("created_at",)
    list_select_related = ("follower", "following")
    ordering = ("-created_at",)
