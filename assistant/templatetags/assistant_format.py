from django import template

from django.utils.safestring import mark_safe

from assistant.services.formatting_service import (
    format_ai_response
)


register = template.Library()


@register.filter
def ai_markdown(content):

    return mark_safe(

        format_ai_response(content)

    )