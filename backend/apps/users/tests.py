from django.conf import settings
from django.test import TestCase
from rest_framework.test import APIClient

from apps.users.models import User, UserSession


class AuthAndSessionTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_creates_user_session_and_httponly_refresh_cookie(self):
        res = self.client.post(
            "/api/auth/register/",
            {
                "firstName": "Karim",
                "lastName": "Erradi",
                "email": "karim@example.com",
                "password": "StrongPassword123!",
                "confirmPassword": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertIn("access", data)
        self.assertEqual(data["user"]["email"], "karim@example.com")
        self.assertIn(settings.REFRESH_COOKIE_NAME, res.cookies)
        self.assertTrue(res.cookies[settings.REFRESH_COOKIE_NAME]["httponly"])

        user = User.objects.get(email="karim@example.com")
        self.assertEqual(UserSession.objects.filter(user=user, is_active=True).count(), 1)

    def test_login_refresh_rotation_and_logout_revocation(self):
        User.objects.create_user(
            username="alice",
            email="alice@example.com",
            password="StrongPassword123!",
            first_name="Alice",
            last_name="Smith",
        )

        # Login sets cookie and creates session
        login_res = self.client.post(
            "/api/auth/login/",
            {"email": "alice@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(login_res.status_code, 200)
        access = login_res.json()["access"]

        # Refresh using HttpOnly cookie rotates jti
        session_before = UserSession.objects.get(user__email="alice@example.com")
        old_jti = session_before.refresh_jti

        refresh_res = self.client.post("/api/auth/refresh/")
        self.assertEqual(refresh_res.status_code, 200)
        self.assertIn("access", refresh_res.json())
        session_before.refresh_from_db()
        self.assertNotEqual(session_before.refresh_jti, old_jti)
        self.assertTrue(session_before.is_active)

        # Profile update persists address
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        prof_res = self.client.patch(
            "/api/auth/profile/",
            {
                "phone": "+212600000000",
                "address": {
                    "fullName": "Alice Smith",
                    "phone": "+212600000000",
                    "street": "10 AI Ave",
                    "city": "Tangier",
                    "state": "Tanger-Tetouan",
                    "postalCode": "90000",
                    "country": "Morocco",
                },
            },
            format="json",
        )
        self.assertEqual(prof_res.status_code, 200)
        self.assertEqual(prof_res.json()["address"]["city"], "Tangier")

        # Sessions endpoint returns active session
        sessions_res = self.client.get("/api/auth/sessions/")
        self.assertEqual(sessions_res.status_code, 200)
        self.assertEqual(len(sessions_res.json()["results"]), 1)
        self.assertTrue(sessions_res.json()["results"][0]["isCurrent"])

        # Logout revokes session and clears cookie
        logout_res = self.client.post("/api/auth/logout/")
        self.assertEqual(logout_res.status_code, 200)
        session_before.refresh_from_db()
        self.assertFalse(session_before.is_active)

        # Subsequent refresh fails cleanly
        after_logout = self.client.post("/api/auth/refresh/")
        self.assertEqual(after_logout.status_code, 401)
