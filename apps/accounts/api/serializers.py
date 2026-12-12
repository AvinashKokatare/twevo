"""Serializers for account REST API endpoints."""

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import Profile


class ProfileSerializer(serializers.ModelSerializer):
    """Serialize the public profile fields shown by account endpoints."""

    avatar = serializers.ImageField(read_only=True)

    class Meta:
        model = Profile
        fields = ("bio", "avatar")


class PublicProfileSerializer(serializers.Serializer):
    """Serialize a public user profile without private account fields."""

    username = serializers.CharField(read_only=True)
    bio = serializers.CharField(read_only=True)
    avatar = serializers.SerializerMethodField()
    follower_count = serializers.IntegerField(read_only=True)
    following_count = serializers.IntegerField(read_only=True)
    post_count = serializers.IntegerField(read_only=True)
    is_following = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = (
            "username",
            "bio",
            "avatar",
            "follower_count",
            "following_count",
            "post_count",
            "is_following",
        )

    def get_avatar(self, obj) -> str | None:
        """Return an absolute avatar URL when one is available."""
        profile = getattr(obj, "profile", None)
        if not profile or not profile.avatar:
            return None
        request = self.context.get("request")
        url = profile.avatar.url
        return request.build_absolute_uri(url) if request else url

    def to_representation(self, instance):
        """Flatten the one-to-one profile bio and avatar fields."""
        data = super().to_representation(instance)
        profile = getattr(instance, "profile", None)
        data["bio"] = profile.bio if profile else ""
        return data


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """Allow an owner to update only bio and avatar."""

    avatar = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Profile
        fields = ("bio", "avatar")


class UserSerializer(serializers.ModelSerializer):
    """Serialize a user and their profile for API responses."""

    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ("id", "username", "email", "profile")


class RegistrationSerializer(serializers.ModelSerializer):
    """Validate and create an account with Django password rules."""

    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password")
        extra_kwargs = {
            "username": {"trim_whitespace": True},
        }

    def validate_password(self, value):
        """Run Django's configured password validators."""
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def create(self, validated_data):
        """Create a user with a hashed password."""
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    """Validate username and password for token login."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
