"""Models for tweets."""

from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.db import models
from PIL import Image, ImageOps


class Tweet(models.Model):
    """Represent a short text post optionally containing an image."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tweets")
    text = models.CharField(max_length=280)
    image = models.ImageField(upload_to="tweet_images/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        """Return a short preview of the tweet."""
        return self.text[:50]

    def save(self, *args, **kwargs):
        """Resize uploaded tweet images to a maximum width of 1200 pixels."""
        super().save(*args, **kwargs)
        if not self.image:
            return
        try:
            with self.image.open("rb") as image_file:
                with Image.open(image_file) as image:
                    image = ImageOps.exif_transpose(image)
                    if image.width <= 1200:
                        return
                    height = round(image.height * (1200 / image.width))
                    resized = image.convert("RGB").resize((1200, height), Image.Resampling.LANCZOS)
                    output = BytesIO()
                    resized.save(output, format="JPEG", quality=85, optimize=True)
            name = self.image.name.rsplit(".", 1)[0] + ".jpg"
            self.image.save(name, ContentFile(output.getvalue()), save=False)
            super().save(update_fields=["image"])
        except (OSError, ValueError):
            return


class Like(models.Model):
    """Represent a user's like on a tweet."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tweet_likes")
    tweet = models.ForeignKey(Tweet, on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("user", "tweet"), name="unique_tweet_like"),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        """Return a readable like description."""
        return f"{self.user.username} likes {self.tweet_id}"


class Comment(models.Model):
    """Represent a reply posted by a user on a tweet."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tweet_comments")
    tweet = models.ForeignKey(Tweet, on_delete=models.CASCADE, related_name="comments")
    text = models.CharField(max_length=280)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        """Return a short comment preview."""
        return self.text[:50]


class Follow(models.Model):
    """Represent one user following another."""

    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name="following")
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name="followers")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("follower", "following"), name="unique_follow"),
            models.CheckConstraint(
                condition=~models.Q(follower=models.F("following")),
                name="cannot_follow_self",
            ),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        """Return a readable follow description."""
        return f"{self.follower.username} follows {self.following.username}"
