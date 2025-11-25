"""
Custom template filters for Finance Tracker
"""
from django import template
from datetime import datetime

register = template.Library()

@register.filter(name='abs')
def absolute_value(value):
    """Return the absolute value of a number"""
    try:
        return abs(float(value))
    except (ValueError, TypeError):
        return 0

@register.filter(name='format_date')
def format_date(value):
    """Format datetime object to readable string"""
    if isinstance(value, datetime):
        return value.strftime('%b %d, %Y')
    return str(value)

@register.filter(name='format_datetime')
def format_datetime(value):
    """Format datetime object with time"""
    if isinstance(value, datetime):
        return value.strftime('%b %d, %Y %I:%M %p')
    return str(value)

@register.filter(name='currency')
def currency_format(value):
    """Format number as currency"""
    try:
        return f"${float(value):,.2f}"
    except (ValueError, TypeError):
        return "$0.00"

@register.filter(name='percentage')
def percentage_format(value):
    """Format number as percentage"""
    try:
        return f"{float(value):.2f}%"
    except (ValueError, TypeError):
        return "0.00%"