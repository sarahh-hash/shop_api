import secrets

from django.contrib.auth import authenticate
from django.core.mail import send_mail
from users.tasks import send_welcome_email

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework_simplejwt.views import TokenObtainPairView

from drf_yasg.utils import swagger_auto_schema

from users.serializers import (
    RegisterValidateSerializer,
    AuthValidateSerializer,
    ConfirmationSerializer,
    CustomTokenObtainPairSerializer
)

from users.models import CustomUser
from users.redis_client import redis_client


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


@swagger_auto_schema(
    method='post',
    request_body=RegisterValidateSerializer
)
@api_view(['POST'])
def registration_api_view(request):

    serializer = RegisterValidateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    code = str(secrets.randbelow(900000) + 100000)

    user = CustomUser.objects.create_user(
        is_active=False,
        **serializer.validated_data
    )

    # Сохраняем код в Redis на 5 минут
    redis_key = f"confirmation_code:{user.id}"

    redis_client.setex(
        redis_key,
        300,
        code
    )

    # Отправляем код на email
    send_mail(
        'Код подтверждения',
        code,
        None,
        [user.email]
    )

    return Response(
        data={'user_id': user.id},
        status=status.HTTP_201_CREATED
    )


@swagger_auto_schema(
    method='post',
    request_body=AuthValidateSerializer
)
@api_view(['POST'])
def authorization_api_view(request):

    serializer = AuthValidateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    user = authenticate(
        request,
        email=serializer.validated_data.get('email'),
        password=serializer.validated_data.get('password')
    )

    if user:

        token, created = Token.objects.get_or_create(user=user)

        return Response(
            data={'key': token.key},
            status=status.HTTP_200_OK
        )

    return Response(
        data={'message': 'Неверный логин или пароль!'},
        status=status.HTTP_401_UNAUTHORIZED
    )


@swagger_auto_schema(
    method='post',
    request_body=ConfirmationSerializer
)
@api_view(['POST'])
def confirmation_api_view(request):

    serializer = ConfirmationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    user_id = serializer.validated_data.get('user_id')
    code = serializer.validated_data.get('code')

    try:
        user = CustomUser.objects.get(id=user_id)
    except CustomUser.DoesNotExist:
        return Response(
            {'message': 'Пользователь не найден!'},
            status=status.HTTP_404_NOT_FOUND
        )

    redis_key = f"confirmation_code:{user.id}"

    saved_code = redis_client.get(redis_key)

    if saved_code is None:
        return Response(
            {'message': 'Код истёк или не существует!'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if saved_code != code:
        return Response(
            {'message': 'Неверный код!'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Удаляем код после успешного использования
    redis_client.delete(redis_key)

    user.is_active = True
    user.save(update_fields=['is_active'])
    send_welcome_email.delay(user.email)
    return Response(
        {'message': 'Пользователь успешно подтверждён!'},
        status=status.HTTP_200_OK
    )