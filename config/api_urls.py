"""Mount the versioned REST API and its app namespaces."""

from django.urls import include, path


urlpatterns = [
    path("", include(("apps.accounts.api.urls", "accounts"), namespace="accounts-api")),
    path("", include(("apps.tweets.api.urls", "tweets"), namespace="tweets-api")),
]
