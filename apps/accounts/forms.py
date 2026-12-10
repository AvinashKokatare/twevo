"""Forms for account registration and profile editing."""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from PIL import Image

from .models import Profile


class RegistrationForm(UserCreationForm):
    """Register a user and collect a required email address."""

    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "password1", "password2")

    def save(self, commit=True):
        """Save the email address along with the user."""
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    """Edit a user's bio and avatar."""

    class Meta:
        model = Profile
        fields = ("bio", "avatar")
        widgets = {
            "bio": forms.Textarea(attrs={"class": "form-control", "rows": 4, "maxlength": 160}),
            "avatar": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean_avatar(self):
        """Validate avatar size and ensure the upload is a real image."""
        avatar = self.cleaned_data.get("avatar")
        if not isinstance(avatar, UploadedFile):
            return avatar
        if getattr(avatar, "size", 0) > 2 * 1024 * 1024:
            raise ValidationError("Avatar size must not exceed 2 MB.")
        content_type = getattr(avatar, "content_type", "")
        if content_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise ValidationError("Avatar must be a JPEG, PNG, or WebP image.")
        try:
            with Image.open(avatar) as image:
                image.verify()
        except Exception as exc:
            raise ValidationError("Upload a valid image file.") from exc
        avatar.seek(0)
        return avatar
