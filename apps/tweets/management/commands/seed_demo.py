"""Seed demo users and social content for local screenshots."""

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from apps.accounts.models import Profile
from apps.tweets.models import Comment, Follow, Like, Tweet


class Command(BaseCommand):
    """Create or update a small deterministic demo dataset."""

    help = "Seed demo users and tweets"

    def handle(self, *args, **options):
        """Create demo users and social activity."""
        demo_users = [
            ("alex", "alex@example.com", "Alex Rivera"),
            ("maya", "maya@example.com", "Maya Chen"),
            ("jordan", "jordan@example.com", "Jordan Patel"),
        ]
        users = {}
        for username, email, display_name in demo_users:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "first_name": display_name.split()[0],
                    "last_name": " ".join(display_name.split()[1:]),
                },
            )
            if created:
                user.set_password("DemoPass!123")
                user.save()
            users[username] = user
            Profile.objects.get_or_create(user=user)

        sample_tweets = [
            ("alex", "Welcome to tweet-app! #django"),
            ("maya", "Building a calm, responsive social feed. #webdev"),
            ("jordan", "A good day for shipping features. #buildinpublic"),
            ("alex", "First light, fresh code, and a strong coffee."),
        ]
        created_tweets = []
        for username, text in sample_tweets:
            tweet, created = Tweet.objects.get_or_create(
                user=users[username],
                text=text,
            )
            created_tweets.append(tweet)
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created tweet: {text[:40]}"))

        Follow.objects.get_or_create(
            follower=users["alex"],
            following=users["maya"],
        )
        Follow.objects.get_or_create(
            follower=users["alex"],
            following=users["jordan"],
        )

        for tweet in created_tweets:
            Like.objects.get_or_create(user=users["maya"], tweet=tweet)
        Comment.objects.get_or_create(
            user=users["jordan"],
            tweet=created_tweets[0],
            defaults={"text": "Looks great!"},
        )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
