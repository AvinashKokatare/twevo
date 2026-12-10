"""Forms for creating and editing tweets."""

from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from PIL import Image

from .models import Comment, Tweet


class TweetForm(forms.ModelForm):
    """Collect tweet text and an optional image."""

    class Meta:
        model = Tweet
        fields = ("text", "image")
        widgets = {
            "text": forms.Textarea(
                attrs={"class": "form-control", "rows": 4, "maxlength": 280, "id": "tweet-text"}
            ),
            "image": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean_image(self):
        """Validate the tweet image type and maximum size."""
        image = self.cleaned_data.get("image")
        if not isinstance(image, UploadedFile):
            return image
        if getattr(image, "size", 0) > 5 * 1024 * 1024:
            raise ValidationError("Image size must not exceed 5 MB.")
        if getattr(image, "content_type", "") not in {"image/jpeg", "image/png", "image/webp"}:
            raise ValidationError("Image must be a JPEG, PNG, or WebP file.")
        try:
            with Image.open(image) as checked_image:
                checked_image.verify()
        except Exception as exc:
            raise ValidationError("Upload a valid image file.") from exc
        image.seek(0)
        return image


class CommentForm(forms.ModelForm):
    """Collect a comment for a tweet."""

    class Meta:
        model = Comment
        fields = ("text",)
        widgets = {
            "text": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "maxlength": 280, "placeholder": "Post a reply"}
            )
        }
