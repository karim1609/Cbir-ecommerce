"""Session and JWT token helpers with HttpOnly refresh cookie handling."""

from __future__ import annotations

from datetime import datetime, timezone as dt_timezone
from typing import Optional

from django.conf import settings
from django.utils import timezone
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import User, UserSession


def extract_client_ip(request) -> Optional[str]:
    """Extract client IP address safely without trusting arbitrary long headers."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        candidate = forwarded.split(",")[0].strip()
        if candidate:
            return candidate[:45]
    remote = request.META.get("REMOTE_ADDR")
    return remote[:45] if remote else None


def extract_user_agent(request) -> str:
    return (request.META.get("HTTP_USER_AGENT") or "")[:512]


def _exp_to_datetime(exp_timestamp: int) -> datetime:
    return datetime.fromtimestamp(exp_timestamp, tz=dt_timezone.utc)


def _blacklist_jti(jti: str) -> None:
    if not jti:
        return
    outstanding = OutstandingToken.objects.filter(jti=jti).first()
    if outstanding:
        BlacklistedToken.objects.get_or_create(token=outstanding)


def set_refresh_cookie(response, refresh_token: str) -> None:
    """Attach the refresh token inside an HttpOnly cookie."""
    max_age = int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=max_age,
        httponly=True,
        secure=getattr(settings, "REFRESH_COOKIE_SECURE", False),
        samesite=getattr(settings, "REFRESH_COOKIE_SAMESITE", "Lax"),
        path=getattr(settings, "REFRESH_COOKIE_PATH", "/api/auth/"),
    )


def clear_refresh_cookie(response) -> None:
    """Expire and remove the HttpOnly refresh token cookie."""
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path=getattr(settings, "REFRESH_COOKIE_PATH", "/api/auth/"),
        samesite=getattr(settings, "REFRESH_COOKIE_SAMESITE", "Lax"),
    )


def create_user_session(user: User, request) -> tuple[str, str, UserSession]:
    """Issue JWT access & refresh tokens and persist a tracked UserSession row."""
    refresh = RefreshToken.for_user(user)
    jti = str(refresh["jti"])
    expires_at = _exp_to_datetime(int(refresh["exp"]))

    session = UserSession.objects.create(
        user=user,
        refresh_jti=jti,
        ip_address=extract_client_ip(request),
        user_agent=extract_user_agent(request),
        is_active=True,
        expires_at=expires_at,
    )
    return str(refresh.access_token), str(refresh), session


def rotate_user_session(raw_refresh: str, request) -> tuple[User, str, str, UserSession]:
    """Validate and rotate an existing refresh token and update its UserSession."""
    try:
        old_token = RefreshToken(raw_refresh)
        old_token.check_blacklist()
    except TokenError as exc:
        raise ValueError("Invalid or expired refresh token.") from exc

    old_jti = str(old_token.get("jti", ""))
    user_id = old_token.get("user_id")
    session = UserSession.objects.select_related("user").filter(
        refresh_jti=old_jti,
        user_id=user_id,
        is_active=True,
    ).first()
    if session is None or session.expires_at <= timezone.now() or not session.user.is_active:
        if session is not None and session.is_active:
            session.revoke()
        raise ValueError("Session is no longer active.")

    # Blacklist rotated refresh token
    try:
        old_token.blacklist()
    except Exception:
        _blacklist_jti(old_jti)

    new_refresh = RefreshToken.for_user(session.user)
    session.refresh_jti = str(new_refresh["jti"])
    session.expires_at = _exp_to_datetime(int(new_refresh["exp"]))
    session.ip_address = extract_client_ip(request) or session.ip_address
    session.user_agent = extract_user_agent(request) or session.user_agent
    session.save(update_fields=["refresh_jti", "expires_at", "ip_address", "user_agent", "last_activity_at"])

    return session.user, str(new_refresh.access_token), str(new_refresh), session


def revoke_session_by_token(raw_refresh: Optional[str]) -> None:
    """Revoke the UserSession and blacklist the refresh token if provided."""
    if not raw_refresh:
        return
    try:
        token = RefreshToken(raw_refresh)
        jti = str(token.get("jti", ""))
        token.blacklist()
    except TokenError:
        return

    session = UserSession.objects.filter(refresh_jti=jti, is_active=True).first()
    if session:
        session.revoke()


def revoke_session_instance(session: UserSession) -> None:
    """Revoke a specific UserSession and blacklist its current refresh JWT ID."""
    _blacklist_jti(session.refresh_jti)
    session.revoke()


def revoke_all_user_sessions(user: User, *, exclude_jti: Optional[str] = None) -> int:
    """Revoke all active sessions for ``user`` (optionally preserving current session)."""
    qs = UserSession.objects.filter(user=user, is_active=True)
    if exclude_jti:
        qs = qs.exclude(refresh_jti=exclude_jti)
    count = 0
    for session in qs:
        revoke_session_instance(session)
        count += 1
    return count


def get_current_jti_from_cookie(request) -> Optional[str]:
    raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
    if not raw_refresh:
        return None
    try:
        token = RefreshToken(raw_refresh)
        return str(token.get("jti", ""))
    except TokenError:
        return None
