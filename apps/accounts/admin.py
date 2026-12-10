from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import User

from .models import Profile


class ProfileInline(admin.StackedInline):
    """Edit a user's profile alongside their account."""

    model = Profile
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """Admin configuration for user profiles."""

    list_display = ("user", "bio", "created_at")
    search_fields = ("user__username", "user__email", "bio")
    list_filter = ("created_at",)
    list_select_related = ("user",)
    ordering = ("-created_at",)


admin.site.unregister(User)


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """Admin configuration for user accounts."""

    inlines = (ProfileInline,)
    list_display = ("username", "email", "first_name", "last_name", "is_staff", "date_joined")
    search_fields = ("username", "email", "first_name", "last_name")
    list_filter = ("is_staff", "is_active", "is_superuser", "date_joined")
    ordering = ("-date_joined",)


admin.site.site_header = "Twevo Admin"
admin.site.site_title = "Twevo Admin"
