"""Views for account REST API authentication and profile endpoints."""

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.generics import ListAPIView, RetrieveAPIView, UpdateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.tweets.models import Follow
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema, extend_schema_view

from apps.accounts.models import Profile
from .serializers import (
    LoginSerializer,
    ProfileUpdateSerializer,
    PublicProfileSerializer,
    RegistrationSerializer,
    UserSerializer,
)


@extend_schema(
    tags=["Authentication"],
    summary="Register an account",
    description="Create a user with Django password validation and return a token.",
    request=RegistrationSerializer,
    examples=[
        OpenApiExample(
            "Registration example",
            value={
                "username": "alice",
                "email": "alice@example.com",
                "password": "StrongPass!123",
            },
        ),
    ],
    responses={
        201: OpenApiResponse(description="Account and token created."),
        400: OpenApiResponse(description="Validation error."),
    },
)
class RegisterView(APIView):
    """Register a user and issue an authentication token."""

    permission_classes = (AllowAny,)

    def post(self, request):
        """Create the account and return the user and token."""
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {"user": UserSerializer(user).data, "token": token.key},
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    tags=["Authentication"],
    summary="Obtain a token",
    description="Authenticate with username and password and return a token.",
    request=LoginSerializer,
    examples=[
        OpenApiExample(
            "Login example",
            value={
                "username": "alice",
                "password": "StrongPass!123",
            },
        ),
    ],
    responses={
        200: OpenApiResponse(description="Authentication token."),
        401: OpenApiResponse(description="Invalid credentials."),
    },
)
class LoginView(APIView):
    """Exchange valid credentials for an authentication token."""

    permission_classes = (AllowAny,)

    def post(self, request):
        """Authenticate the supplied username and password."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if user is None:
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key})


@extend_schema(
    tags=["Authentication"],
    summary="Log out",
    description="Delete the token belonging to the authenticated user.",
    request=None,
    responses={204: OpenApiResponse(description="Token deleted.")},
)
class LogoutView(APIView):
    """Delete the current user's authentication token."""

    permission_classes = (IsAuthenticated,)

    def post(self, request):
        """Invalidate the supplied token."""
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    tags=["Authentication"],
    summary="Get current user",
    description="Return request.user and profile information.",
    request=None,
    responses={200: UserSerializer},
)
class MeView(APIView):
    """Return the authenticated user and profile."""

    permission_classes = (IsAuthenticated,)

    def get(self, request):
        """Return request.user without accepting a user ID."""
        user = User.objects.select_related("profile").get(pk=request.user.pk)
        return Response(UserSerializer(user).data)


class PublicUserQueryMixin:
    """Add profile counts and following state with no per-row queries."""

    def get_public_user_queryset(self):
        """Build a queryset optimized for public profile serialization."""
        queryset = User.objects.select_related("profile").annotate(
            follower_count=Count("followers", distinct=True),
            following_count=Count("following", distinct=True),
            post_count=Count("tweets", distinct=True),
        )
        if self.request.user.is_authenticated:
            queryset = queryset.annotate(
                is_following=Exists(
                    Follow.objects.filter(
                        follower=self.request.user,
                        following=OuterRef("pk"),
                    )
                )
            )
        else:
            queryset = queryset.annotate(
                is_following=Exists(Follow.objects.none())
            )
        return queryset


@extend_schema(
    tags=["Users"],
    summary="List public profiles",
    description="List paginated public profiles, optionally filtered by username search.",
)
class UserListView(PublicUserQueryMixin, ListAPIView):
    """List public profiles with username search."""

    serializer_class = PublicProfileSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        """Search usernames case-insensitively."""
        queryset = self.get_public_user_queryset()
        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(username__icontains=search)
        return queryset.order_by("username")


@extend_schema(
    tags=["Users"],
    summary="Get a public profile",
    description="Retrieve public profile fields and social counts by username.",
)
class PublicUserDetailView(PublicUserQueryMixin, RetrieveAPIView):
    """Retrieve one public profile by username."""

    serializer_class = PublicProfileSerializer
    permission_classes = (AllowAny,)
    lookup_field = "username"
    lookup_url_kwarg = "username"

    def get_queryset(self):
        """Return the annotated public profile queryset."""
        return self.get_public_user_queryset()


@extend_schema(
    tags=["Users"],
    summary="Update my profile",
    description="Update only the authenticated user's bio and avatar.",
)
class ProfileMeUpdateView(UpdateAPIView):
    """Update only the authenticated user's profile."""

    serializer_class = ProfileUpdateSerializer
    permission_classes = (IsAuthenticated,)
    http_method_names = ("patch", "options")

    def get_object(self):
        """Return the profile owned by request.user."""
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile


@extend_schema(
    tags=["Follows"],
    summary="Toggle follow",
    description="Follow or unfollow a user; users cannot follow themselves.",
    request=None,
    responses={
        200: OpenApiResponse(description="Updated following state and follower count."),
        400: OpenApiResponse(description="A user cannot follow themselves."),
    },
)
class FollowToggleView(APIView):
    """Toggle whether request.user follows a named public profile."""

    permission_classes = (IsAuthenticated,)

    def post(self, request, username):
        """Create or remove the follow from request.user to the target."""
        target = get_object_or_404(User, username=username)
        if target == request.user:
            return Response(
                {"detail": "You cannot follow yourself."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        follow, created = Follow.objects.get_or_create(
            follower=request.user,
            following=target,
        )
        if not created:
            follow.delete()
            following = False
        else:
            following = True
        return Response(
            {
                "following": following,
                "follower_count": target.followers.count(),
            }
        )


@extend_schema(
    tags=["Follows"],
    summary="List followers",
    description="Return a paginated list of users following the named profile.",
)
class FollowersListView(PublicUserQueryMixin, ListAPIView):
    """Paginate users following a named public profile."""

    serializer_class = PublicProfileSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        """Resolve the target and return its follower users."""
        target = get_object_or_404(
            User,
            username=self.kwargs["username"],
        )
        queryset = self.get_public_user_queryset().filter(
            following__following=target
        )
        return queryset.order_by("username")


@extend_schema(
    tags=["Follows"],
    summary="List following",
    description="Return a paginated list of users followed by the named profile.",
)
class FollowingListView(PublicUserQueryMixin, ListAPIView):
    """Paginate users followed by a named public profile."""

    serializer_class = PublicProfileSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        """Resolve the target and return users it follows."""
        target = get_object_or_404(
            User,
            username=self.kwargs["username"],
        )
        queryset = self.get_public_user_queryset().filter(
            followers__follower=target
        )
        return queryset.order_by("username")
