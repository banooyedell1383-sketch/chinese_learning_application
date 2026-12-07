from django import template

register = template.Library()

_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


@register.filter
def fa(value):
    """اعداد لاتین را به رقم‌های فارسی تبدیل می‌کند: 109 → ۱۰۹"""
    return str(value).translate(_DIGITS)
