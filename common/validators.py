from datetime import date

from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.tokens import Token


def validate_product_creation_age(token):
    birthdate_claim = token.get('birthdate') if isinstance(token, Token) else None
    try:
        birthdate = date.fromisoformat(birthdate_claim)
    except (TypeError, ValueError):
        raise PermissionDenied('Укажите дату рождения, чтобы создать продукт.')

    today = timezone.localdate()
    birthday_passed = (today.month, today.day) >= (birthdate.month, birthdate.day)
    age = today.year - birthdate.year - int(not birthday_passed)
    if age < 18:
        raise PermissionDenied('Вам должно быть 18 лет, чтобы создать продукт.')
