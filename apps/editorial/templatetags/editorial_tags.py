from django import template

from apps.editorial.markdown_utils import render_safe_markdown

register = template.Library()


@register.filter(name="render_markdown")
def render_markdown_filter(value: str) -> str:
    """Render sanitized Markdown HTML in Django templates."""
    return render_safe_markdown(value)
