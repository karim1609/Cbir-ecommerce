from django.conf import settings
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.models import UserSession
from apps.users.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
    UserSessionSerializer,
)
from apps.users.services import (
    clear_refresh_cookie,
    create_user_session,
    get_current_jti_from_cookie,
    revoke_all_user_sessions,
    revoke_session_by_token,
    revoke_session_instance,
    rotate_user_session,
    set_refresh_cookie,
)

User = get_user_model()


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        access, refresh, _ = create_user_session(user, request)
        response = Response(
            {
                "user": UserSerializer(user).data,
                "access": access,
            },
            status=status.HTTP_201_CREATED,
        )
        set_refresh_cookie(response, refresh)
        return response


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]

        user = User.objects.filter(email__iexact=email).first()
        if user is None or not user.check_password(password) or not user.is_active:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])

        access, refresh, _ = create_user_session(user, request)
        response = Response(
            {
                "user": UserSerializer(user).data,
                "access": access,
            },
            status=status.HTTP_200_OK,
        )
        set_refresh_cookie(response, refresh)
        return response


class RefreshTokenView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if not raw_refresh:
            return Response(
                {"detail": "Refresh cookie missing."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            user, access, new_refresh, _ = rotate_user_session(raw_refresh, request)
        except ValueError as exc:
            response = Response({"detail": str(exc)}, status=status.HTTP_401_UNAUTHORIZED)
            clear_refresh_cookie(response)
            return response

        response = Response(
            {
                "user": UserSerializer(user).data,
                "access": access,
            },
            status=status.HTTP_200_OK,
        )
        set_refresh_cookie(response, new_refresh)
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        revoke_session_by_token(raw_refresh)
        response = Response({"detail": "Logged out successfully."}, status=status.HTTP_200_OK)
        clear_refresh_cookie(response)
        return response


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(
            instance=request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)

    def delete(self, request):
        user = request.user
        revoke_all_user_sessions(user)
        user.is_active = False
        user.save(update_fields=["is_active"])
        response = Response({"detail": "Account deactivated."}, status=status.HTTP_200_OK)
        clear_refresh_cookie(response)
        return response


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["newPassword"])
        request.user.save(update_fields=["password"])

        current_jti = get_current_jti_from_cookie(request)
        revoke_all_user_sessions(request.user, exclude_jti=current_jti)
        return Response({"detail": "Password updated successfully."}, status=status.HTTP_200_OK)


class SessionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sessions = UserSession.objects.filter(
            user=request.user,
            is_active=True,
            expires_at__gt=timezone.now(),
        )
        current_jti = get_current_jti_from_cookie(request)
        serializer = UserSessionSerializer(
            sessions,
            many=True,
            context={"current_jti": current_jti},
        )
        return Response({"results": serializer.data}, status=status.HTTP_200_OK)


class SessionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, session_id):
        session = get_object_or_404(UserSession, id=session_id, user=request.user)
        current_jti = get_current_jti_from_cookie(request)
        is_current = bool(current_jti and session.refresh_jti == current_jti)

        revoke_session_instance(session)
        response = Response({"detail": "Session revoked."}, status=status.HTTP_200_OK)
        if is_current:
            clear_refresh_cookie(response)
        return response


class RevokeOtherSessionsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        current_jti = get_current_jti_from_cookie(request)
        revoked_count = revoke_all_user_sessions(request.user, exclude_jti=current_jti)
        return Response(
            {"detail": "Other sessions revoked.", "revoked": revoked_count},
            status=status.HTTP_200_OK,
        )
