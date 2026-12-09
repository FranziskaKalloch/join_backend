from unittest.mock import patch

from django.db import IntegrityError
from contact_app.models import Contact
from datetime import timedelta

from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User



class SignUpTest(APITestCase):
    def test_signUp(self):
        ''' Ensure we can create a new Sign-Up object '''
        url = reverse('sign-up')
        data = {
            "full_name": "Lisa Meier",
            "email": "lisa.meier@example.de",
            "password": "JoinTest2026!",
            "confirm_password": "JoinTest2026!",
            "privacy_policy": True
        }
        
        email = data['email']
        
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data, {"full_name": "Lisa Meier", "email": "lisa.meier@example.de"}) #Verifies that the response contains exactly the expected full name and email address.
        self.assertTrue(User.objects.filter(email=email).exists()) # Account existence: Verifies that an account exists with the submitted email address.
        self.assertEqual(User.objects.filter(email=email).count(), 1) #Account count: Verifies that exactly one account exists with the submitted email address.
    
    def test_privacy_policy_isFalse(self):
        ''' Verifies that sign-up is rejected when the privacy policy is not accepted. '''
        url = reverse('sign-up')
        data = {
            "full_name": "Lisa Meier",
            "email": "lisa.meier@example.de",
            "password": "JoinTest2026!",
            "confirm_password": "JoinTest2026!",
            "privacy_policy": False
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("privacy_policy", response.data) # # Verifies that the response data contains the "privacy_policy" key.


# These tests cover JWT-cookie behavior with the default test client.
# CSRF enforcement is exercised separately in test_csrf.py using an enforcing client.


class ProtectedAuthProbe(APIView):
    """Test-only view exercising the configured authentication and permissions."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "user_id": request.user.pk,
            "token_user_id": request.auth[api_settings.USER_ID_CLAIM],
        })


def expired_token(token):
    """Return a signed token whose expiry is already in the past."""
    token.set_exp(
        from_time=timezone.now() - timedelta(hours=1),
        lifetime=timedelta(seconds=1),
    )
    return str(token)


class AuthFlowTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="regular@example.invalid",
            password="JoinTest2026!",
            first_name="Lisa",
            last_name="Meier",
        )

    def assert_auth_cookies(self, response):
        for name, lifetime, token_class in (
            ("access", api_settings.ACCESS_TOKEN_LIFETIME, AccessToken),
            ("refresh", api_settings.REFRESH_TOKEN_LIFETIME, RefreshToken),
        ):
            with self.subTest(cookie=name):
                self.assertIn(name, response.cookies)
                cookie = response.cookies[name]
                self.assertTrue(cookie["httponly"])
                self.assertTrue(cookie["secure"])
                self.assertEqual(cookie["samesite"], "Lax")
                self.assertEqual(cookie["path"], "/")
                self.assertEqual(int(cookie["max-age"]), int(lifetime.total_seconds()))
                token = token_class(cookie.value)
                self.assertEqual(
                    token["exp"] - token["iat"], int(lifetime.total_seconds())
                )
                self.assertNotIn(name, response.data or {})
        access = AccessToken(response.cookies["access"].value)
        refresh = RefreshToken(response.cookies["refresh"].value)
        self.assertEqual(
            access[api_settings.USER_ID_CLAIM], refresh[api_settings.USER_ID_CLAIM]
        )

    def assert_cookies_deleted(self, response):
        for name in ("access", "refresh"):
            with self.subTest(cookie=name):
                self.assertIn(name, response.cookies)
                self.assertEqual(response.cookies[name].value, "")
                self.assertEqual(str(response.cookies[name]["max-age"]), "0")
                self.assertEqual(response.cookies[name]["path"], "/")

    def login(self):
        response = self.client.post(reverse("login"), {
            "email": self.user.email,
            "password": "JoinTest2026!",
        }, format="json", secure=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response

    def protected_request(self, access=None):
        request = APIRequestFactory().get("/test-only/protected/", secure=True)
        if access is not None:
            request.COOKIES["access"] = access
        return ProtectedAuthProbe.as_view()(request)


class RegistrationValidationTests(APITestCase):
    def test_invalid_registration_creates_no_user(self):
        valid_data = {
            "full_name": "Lisa Meier",
            "email": "lisa@example.invalid",
            "password": "JoinTest2026!",
            "confirm_password": "JoinTest2026!",
            "privacy_policy": True,
        }
        cases = (
            {"confirm_password": "DifferentPassword!"},
            {"full_name": "Lisa"},
            {"email": "not-an-email"},
            {"password": "short", "confirm_password": "short"},
            {"email": None},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                response = self.client.post(
                    reverse("sign-up"), {**valid_data, **changes},
                    format="json", secure=True,
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertFalse(User.objects.exists())

    def test_registration_hashes_password_and_rejects_duplicate_email(self):
        data = {
            "full_name": "Lisa Meier",
            "email": "lisa@example.invalid",
            "password": "JoinTest2026!",
            "confirm_password": "JoinTest2026!",
            "privacy_policy": True,
        }
        response = self.client.post(reverse("sign-up"), data, format="json", secure=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email=data["email"])
        self.assertTrue(user.check_password(data["password"]))
        self.assertNotEqual(user.password, data["password"])
        self.assertFalse(user.is_guest)
        self.assertIsNone(user.expires_at)
        self.assertNotIn("password", response.data)
        duplicate = self.client.post(reverse("sign-up"), data, format="json", secure=True)
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.count(), 1)


class LoginCookieTests(AuthFlowTestCase):
    def test_login_returns_user_and_sets_valid_httponly_cookies(self):
        response = self.login()
        self.assert_auth_cookies(response)
        self.assertEqual(response.data["user"], {
            "id": self.user.pk, "full_name": "Lisa Meier",
        })
        token = AccessToken(response.cookies["access"].value)
        self.assertEqual(str(token[api_settings.USER_ID_CLAIM]), str(self.user.pk))

    def test_wrong_password_or_unknown_email_sets_no_auth_cookies(self):
        for email, password in (
            (self.user.email, "WrongPassword!"),
            ("unknown@example.invalid", "JoinTest2026!"),
        ):
            with self.subTest(email=email):
                response = self.client.post(reverse("login"), {
                    "email": email, "password": password,
                }, format="json", secure=True)
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
                self.assertNotIn("access", response.cookies)
                self.assertNotIn("refresh", response.cookies)

    def test_login_rejects_inactive_user(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        response = self.client.post(reverse("login"), {
            "email": self.user.email, "password": "JoinTest2026!",
        }, format="json", secure=True)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("access", response.cookies)


class GuestLoginTests(AuthFlowTestCase):
    def test_guest_login_creates_expiring_user_without_usable_password(self):
        before = timezone.now()
        response = self.client.post(reverse("guest-login"), {}, format="json", secure=True)
        after = timezone.now()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assert_auth_cookies(response)
        token = AccessToken(response.cookies["access"].value)
        guest = User.objects.get(pk=token[api_settings.USER_ID_CLAIM])
        self.assertTrue(guest.is_guest)
        self.assertFalse(guest.has_usable_password())
        self.assertGreaterEqual(guest.expires_at, before + timedelta(hours=24))
        self.assertLessEqual(guest.expires_at, after + timedelta(hours=24))

    def test_independent_guests_have_different_accounts_and_emails(self):
        guests = []
        for _ in range(2):
            response = APIClient().post(
                reverse("guest-login"), {}, format="json", secure=True,
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            token = AccessToken(response.cookies["access"].value)
            guests.append(User.objects.get(pk=token[api_settings.USER_ID_CLAIM]))
        self.assertNotEqual(guests[0].pk, guests[1].pk)
        self.assertNotEqual(guests[0].email, guests[1].email)


class RefreshCookieTests(AuthFlowTestCase):
    # With no access authenticators, DRF has no WWW-Authenticate header and
    # renders NotAuthenticated / InvalidToken as 403 responses.
    def test_refresh_rotates_cookies_and_rejects_old_refresh_token(self):
        original = self.login().cookies["refresh"].value
        response = self.client.post(reverse("refresh"), {}, format="json", secure=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assert_auth_cookies(response)
        self.assertNotEqual(response.cookies["refresh"].value, original)
        token = AccessToken(response.cookies["access"].value)
        self.assertEqual(str(token[api_settings.USER_ID_CLAIM]), str(self.user.pk))
        second = self.client.post(reverse("refresh"), {}, format="json", secure=True)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        replay_client = APIClient()
        replay_client.cookies["refresh"] = original
        replay = replay_client.post(reverse("refresh"), {}, format="json", secure=True)
        self.assertEqual(replay.status_code, status.HTTP_403_FORBIDDEN)
        self.assertNotIn("access", replay.cookies)

    def test_refresh_succeeds_with_expired_access_cookie(self):
        self.login()
        self.client.cookies["access"] = expired_token(AccessToken.for_user(self.user))
        response = self.client.post(reverse("refresh"), {}, format="json", secure=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assert_auth_cookies(response)

    def test_refresh_rejects_missing_invalid_or_expired_refresh_cookie(self):
        for value in (None, "not-a-token", expired_token(RefreshToken.for_user(self.user))):
            with self.subTest(value_type="missing" if value is None else "invalid"):
                client = APIClient()
                if value is not None:
                    client.cookies["refresh"] = value
                response = client.post(reverse("refresh"), {}, format="json", secure=True)
                self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
                self.assertNotIn("access", response.cookies)
                self.assertNotIn("refresh", response.cookies)


class LogoutTests(AuthFlowTestCase):
    def test_logout_preserves_regular_user_and_revokes_refresh(self):
        refresh = self.login().cookies["refresh"].value
        response = self.client.post(reverse("logout"), {}, format="json", secure=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assert_cookies_deleted(response)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        with self.assertRaises(TokenError):
            RefreshToken(refresh)

    def test_guest_logout_deletes_only_own_guest(self):
        other_guest_response = APIClient().post(
            reverse("guest-login"), {}, format="json", secure=True,
        )
        self.assertEqual(other_guest_response.status_code, status.HTTP_201_CREATED)
        other_guest_id = AccessToken(other_guest_response.cookies["access"].value)[
            api_settings.USER_ID_CLAIM
        ]
        response = self.client.post(reverse("guest-login"), {}, format="json", secure=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        access = response.cookies["access"].value
        guest_id = AccessToken(access)[api_settings.USER_ID_CLAIM]
        logout = self.client.post(reverse("logout"), {}, format="json", secure=True)
        self.assertEqual(logout.status_code, status.HTTP_200_OK)
        self.assert_cookies_deleted(logout)
        self.assertFalse(User.objects.filter(pk=guest_id).exists())
        self.assertTrue(User.objects.filter(pk=other_guest_id, is_guest=True).exists())
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        self.assertEqual(
            self.protected_request(access).status_code, status.HTTP_401_UNAUTHORIZED,
        )

    def test_logout_without_valid_tokens_is_repeatable_and_clears_cookies(self):
        for refresh in (None, "invalid", expired_token(RefreshToken.for_user(self.user))):
            with self.subTest(refresh="missing" if refresh is None else "invalid"):
                client = APIClient()
                client.cookies["access"] = "invalid"
                if refresh is not None:
                    client.cookies["refresh"] = refresh
                for _ in range(2):
                    response = client.post(reverse("logout"), {}, format="json", secure=True)
                    self.assertEqual(response.status_code, status.HTTP_200_OK)
                    self.assert_cookies_deleted(response)
                self.assertTrue(User.objects.filter(pk=self.user.pk).exists())


class CookieAuthenticationTests(AuthFlowTestCase):
    def test_valid_cookie_identifies_user_on_protected_view(self):
        access = self.login().cookies["access"].value
        response = self.protected_request(access)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user_id"], self.user.pk)
        self.assertEqual(str(response.data["token_user_id"]), str(self.user.pk))

    def test_protected_view_rejects_missing_invalid_expired_and_wrong_type_tokens(self):
        tokens = (
            None,
            "not-a-token",
            expired_token(AccessToken.for_user(self.user)),
            str(RefreshToken.for_user(self.user)),
        )
        for index, token in enumerate(tokens):
            with self.subTest(case=index):
                response = self.protected_request(token)
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_user_cannot_access_protected_view(self):
        access = str(AccessToken.for_user(self.user))
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        response = self.protected_request(access)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class GuestExpiryTests(AuthFlowTestCase):
    """Account expiry must be enforced independently of JWT expiry."""

    def create_guest_session(self, account_expiry):
        response = self.client.post(
            reverse("guest-login"), {}, format="json", secure=True,
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        access = response.cookies["access"].value
        refresh = response.cookies["refresh"].value
        user_id = AccessToken(access)[api_settings.USER_ID_CLAIM]
        # Only expire the account. Both JWTs deliberately remain valid so the
        # test cannot pass just because their independent expiry was reached.
        User.objects.filter(pk=user_id).update(expires_at=account_expiry)
        return user_id, access, refresh

    def test_expired_guest_cannot_access_protected_view_with_valid_access_token(self):
        _, access, _ = self.create_guest_session(
            timezone.now() - timedelta(seconds=1),
        )
        response = self.protected_request(access)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("user_id", response.data)

    def test_expired_guest_cannot_refresh_with_valid_refresh_token(self):
        self.create_guest_session(timezone.now() - timedelta(seconds=1))
        response = self.client.post(
            reverse("refresh"), {}, format="json", secure=True,
        )
        # This view has no authenticators, so authentication errors are 403.
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertNotIn("access", response.cookies)
        self.assertNotIn("refresh", response.cookies)

    def test_unexpired_guest_can_access_protected_view(self):
        user_id, access, _ = self.create_guest_session(
            timezone.now() + timedelta(hours=1),
        )
        response = self.protected_request(access)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(str(response.data["user_id"]), str(user_id))

    def test_refresh_does_not_extend_guest_account_expiry(self):
        expires_at = timezone.now() + timedelta(hours=1)
        user_id, _, _ = self.create_guest_session(expires_at)
        response = self.client.post(
            reverse("refresh"), {}, format="json", secure=True,
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assert_auth_cookies(response)
        self.assertEqual(User.objects.get(pk=user_id).expires_at, expires_at)


class RegistrationContactTests(APITestCase):
    """Verify atomic registration without taking over existing demo contacts."""

    def payload(self, **changes):
        """Return valid registration data with optional overrides."""
        return {
            "full_name": "Lisa Maria Meier", "email": "lisa@example.invalid",
            "password": "JoinTest2026!", "confirm_password": "JoinTest2026!",
            "privacy_policy": True, **changes,
        }

    def test_registration_creates_a_linked_contact_without_phone(self):
        response = self.client.post(reverse("sign-up"), self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="lisa@example.invalid")
        contact = Contact.objects.get(user=user)
        self.assertEqual(Contact.objects.count(), 1)
        self.assertEqual((contact.first_name, contact.last_name), ("Lisa", "Maria Meier"))
        self.assertEqual(contact.email, user.email)
        self.assertEqual(contact.phone, "")
        contact.full_clean()

    def test_existing_contact_email_is_rejected_without_modifying_contact(self):
        contact = Contact.objects.create(first_name="Demo", last_name="Contact",
                                         email="LISA@example.invalid", phone="123456")
        response = self.client.post(reverse("sign-up"), self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertFalse(User.objects.exists())
        contact.refresh_from_db()
        self.assertIsNone(contact.user_id)
        self.assertEqual(contact.first_name, "Demo")
        self.assertEqual(Contact.objects.count(), 1)

    def test_existing_user_email_is_rejected_case_insensitively(self):
        User.objects.create_user(email="LISA@example.invalid", password="JoinTest2026!",
                                 first_name="Existing", last_name="User")
        response = self.client.post(reverse("sign-up"), self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertEqual(User.objects.count(), 1)
        self.assertFalse(Contact.objects.exists())

    def test_contact_write_failure_rolls_back_user_creation(self):
        with patch("auth_app.api.serializers.Contact.objects.create", side_effect=IntegrityError):
            response = self.client.post(reverse("sign-up"), self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.exists())
        self.assertFalse(Contact.objects.exists())

    def test_invalid_registration_creates_neither_user_nor_contact(self):
        response = self.client.post(reverse("sign-up"), self.payload(privacy_policy=False),
                                    format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.exists())
        self.assertFalse(Contact.objects.exists())


class CurrentUserTests(AuthFlowTestCase):
    """Exercise the user endpoint with real cookie authentication."""

    def test_login_then_user_endpoint_returns_only_own_public_profile(self):
        contact = Contact.objects.create(user=self.user, first_name="Lisa", last_name="Meier",
                                         email=self.user.email)
        self.login()
        response = self.client.get("/api/auth/user/", {"id": 9999}, secure=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {
            "id": self.user.pk, "email": self.user.email, "first_name": "Lisa",
            "last_name": "Meier", "full_name": "Lisa Meier", "is_guest": False,
            "contact_id": contact.pk,
        })

    def test_old_account_without_contact_returns_null_contact_id(self):
        self.login()
        response = self.client.get(reverse("current-user"), secure=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["contact_id"])
        self.assertFalse(Contact.objects.exists())

    def test_registration_login_and_user_endpoint_share_contact_id(self):
        data = {"full_name": "New Person", "email": "new@example.invalid",
                "password": "JoinTest2026!", "confirm_password": "JoinTest2026!",
                "privacy_policy": True}
        self.assertEqual(self.client.post(reverse("sign-up"), data, format="json").status_code, 201)
        login = self.client.post(reverse("login"), {
            "email": data["email"], "password": data["password"],
        }, format="json", secure=True)
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        response = self.client.get(reverse("current-user"), secure=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        contact = Contact.objects.get(user_id=response.data["id"])
        self.assertEqual(response.data["contact_id"], contact.pk)

    def test_guest_user_profile_has_guest_flag_and_no_contact(self):
        login = self.client.post(reverse("guest-login"), {}, format="json", secure=True)
        self.assertEqual(login.status_code, status.HTTP_201_CREATED)
        response = self.client.get(reverse("current-user"), secure=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["is_guest"])
        self.assertIsNone(response.data["contact_id"])
        self.assertFalse(Contact.objects.exists())

    def test_user_endpoint_rejects_missing_invalid_and_expired_cookies(self):
        for access in (None, "invalid", expired_token(AccessToken.for_user(self.user))):
            with self.subTest(access=access):
                client = APIClient()
                if access is not None:
                    client.cookies["access"] = access
                response = client.get(reverse("current-user"), secure=True)
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_endpoint_is_read_only(self):
        self.login()
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(reverse("current-user"),
                                                        {"first_name": "Changed"}, format="json")
                self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Lisa")

    def test_logout_ends_access_to_user_endpoint(self):
        self.login()
        self.client.post(reverse("logout"), {}, format="json", secure=True)
        response = self.client.get(reverse("current-user"), secure=True)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
