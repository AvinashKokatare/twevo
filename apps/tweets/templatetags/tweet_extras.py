"""Template filters for tweet rendering."""

import html
import re
from urllib.parse import quote

from django import template
from django.urls import reverse
from django.utils.safestring import mark_safe


register = template.Library()


@register.filter
def linkify_hashtags(text):
    """Convert hashtags in text to links to the hashtag search."""
    if not text:
        return ""
    escaped = html.escape(str(text))
    pattern = re.compile(r"(#[A-Za-z0-9_]+)")

    def replace(match):
        tag = match.group(1)
        value = quote(tag)
        url = f"{reverse('tweets:feed')}?q={value}"
        return f'<a class="hashtag-link" href="{url}">{tag}</a>'

    linked = pattern.sub(replace, escaped)
    return mark_safe(linked.replace("\n", "<br>"))
