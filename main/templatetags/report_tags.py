from django import template

from main.reports.common import format_money

register = template.Library()


@register.filter
def money(value):
    """Денежная сумма в формате 1 234,56."""
    return format_money(value)
