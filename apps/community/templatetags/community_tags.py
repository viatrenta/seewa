from django import template
from django.contrib.contenttypes.models import ContentType

from apps.community.views import build_comments_context

register = template.Library()


@register.inclusion_tag("community/partials/comments_section.html", takes_context=True)
def render_comments(context, obj):
    """Render the HTMX-powered comments section for any supported model object."""
    request = context["request"]
    content_type = ContentType.objects.get_for_model(obj.__class__)
    return build_comments_context(request, content_type, obj.pk)
