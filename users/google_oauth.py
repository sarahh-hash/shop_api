import os

import requests
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import CreateAPIView
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import CustomUser
from users.serializers import OauthCodeSerializer


class GoogleLoginAPIView(CreateAPIView):
    serializer_class = OauthCodeSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        code = serializer.validated_data.get("code")

        token_response = requests.post(
            url="https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": os.environ.get("GOOGLE_CLIENT_ID"),
                "client_secret": os.environ.get("GOOGLE_CLIENT_SECRET"),
                "redirect_uri": os.environ.get("GOOGLE_REDIRECT_URI"),
                "grant_type": "authorization_code"
            },
            timeout=10
        )

        if token_response.status_code != 200:
            return Response(
                {"error": "Google token exchange failed"},
                status=status.HTTP_400_BAD_REQUEST
            )

        token = token_response.json()
        access_token = token.get("access_token")

        if not access_token:
            return Response(
                {"error": "Invalid access token"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user_response = requests.get(
            url="https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10
        )

        if user_response.status_code != 200:
            return Response(
                {"error": "Failed to get Google user information"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user_info = user_response.json()

        email = user_info.get("email")

        if not email or not user_info.get("email_verified"):
            return Response(
                {"error": "Google email is not verified"},
                status=status.HTTP_400_BAD_REQUEST
            )
        

        user, created = CustomUser.objects.get_or_create(
            email=email,
            defaults={
                "first_name": user_info.get("given_name", ""),
                "last_name": user_info.get("family_name", ""),
                "registration_source": "google",
                "is_active": True,
            }
        )
        from django.utils import timezone

        user.is_active = True
        user.last_login = timezone.now()
        user.save()

        if not created:
            user.first_name = user_info.get("given_name", user.first_name)
            user.last_name = user_info.get("family_name", user.last_name)
            user.is_active = True

        user.last_login = timezone.now()
        user.save()

        refresh = RefreshToken.for_user(user)
        refresh["email"] = user.email
        refresh["is_staff"] = user.is_staff
        refresh["hands"] = user.hands

        return Response(
            {
                "access_token": str(refresh.access_token),
                "refresh_token": str(refresh)
            },
            status=status.HTTP_200_OK
        )