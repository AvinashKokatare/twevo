"""Serializers for tweet REST API endpoints."""

from django.core.files.uploadedfile import UploadedFile
from django.db.models import Count, Exists, OuterRef
from PIL import Image
from rest_framework import serializers

from apps.tweets.models import Comment, Like, Tweet


class CommentSerializer(serializers.ModelSerializer):
    """Serialize a tweet comment and its public author."""

    author = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ("id", "author", "text", "created_at")
        read_only_fields = ("id", "created_at")
        extra_kwargs = {
            "text": {"max_length": 280},
        }

    def get_author(self, obj) -> str:
        """Return the comment author's username."""
        return obj.user.username

    def create(self, validated_data):
        """Set the commenter and tweet from the request and URL."""
        return Comment.objects.create(
            user=self.context["request"].user,
            tweet=self.context["tweet"],
            **validated_data,
        )


class TweetAuthorSerializer(serializers.Serializer):
    """Serialize the public fields needed for a tweet author."""

    username = serializers.CharField(read_only=True)
    avatar = serializers.SerializerMethodField()

    def get_avatar(self, obj) -> str | None:
        """Return an absolute profile avatar URL when available."""
        profile = getattr(obj, "profile", None)
        if not profile or not profile.avatar:
            return None
        request = self.context.get("request")
        url = profile.avatar.url
        return request.build_absolute_uri(url) if request else url


class TweetSerializer(serializers.ModelSerializer):
    """Serialize tweet content, author, and social counts."""

    author = TweetAuthorSerializer(source="user", read_only=True)
    like_count = serializers.IntegerField(read_only=True)
    comment_count = serializers.IntegerField(read_only=True)
    liked_by_me = serializers.BooleanField(read_only=True)

    class Meta:
        model = Tweet
        fields = (
            "id",
            "author",
            "text",
            "image",
            "created_at",
            "like_count",
            "comment_count",
            "liked_by_me",
        )
        read_only_fields = ("id", "created_at")
        extra_kwargs = {
            "text": {"max_length": 280},
        }

    def validate_image(self, image):
        """Reuse the site's JPEG, PNG, and WebP image rules."""
        if not isinstance(image, UploadedFile):
            return image
        if getattr(image, "size", 0) > 5 * 1024 * 1024:
            raise serializers.ValidationError("Image size must not exceed 5 MB.")
        if getattr(image, "content_type", "") not in {
            "image/jpeg",
            "image/png",
            "image/webp",
        }:
            raise serializers.ValidationError(
                "Image must be a JPEG, PNG, or WebP file."
            )
        try:
            with Image.open(image) as checked_image:
                checked_image.verify()
        except Exception as exc:
            raise serializers.ValidationError("Upload a valid image file.") from exc
        image.seek(0)
        return image

    def create(self, validated_data):
        """Set the author from request.user rather than request data."""
        return Tweet.objects.create(user=self.context["request"].user, **validated_data)
