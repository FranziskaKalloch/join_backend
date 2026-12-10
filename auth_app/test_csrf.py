from datetime import timedelta

from django.conf import settings
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from contact_app.models import Contact
from tasks_app.models import Subtask, Task
from .models import User


class ApiCsrfTests(APITestCase):
    """Verify CSRF enforcement through real URLs with Django's checks enabled."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="csrf@example.invalid", password="JoinTest2026!",
            first_name="Demo", last_name="User",
        )
        cls.contact = Contact.objects.create(
            first_name="Demo", last_name="Contact", email="contact@example.invalid",
        )
        cls.task = Task.objects.create(
            title="Original task", due_date="2027-01-15", category="userStory",
        )
        cls.subtask = Subtask.objects.create(task=cls.task, title="Original subtask")

    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)

    def bootstrap(self, client=None):
        """Obtain the cookie and masked token from the public bootstrap endpoint."""
        client = client or self.client
        response = client.get(reverse("csrf-token"), secure=True)
        self.assertEqual(response.status_code, 200)
        return response.data["csrfToken"]

    def headers(self, token, origin="https://testserver"):
        """Build the browser headers required for a same-origin HTTPS write."""
        return {"HTTP_X_XSRF_TOKEN": token, "HTTP_ORIGIN": origin}

    def authenticate(self):
        """Set a valid access cookie independently of the login endpoint."""
        self.client.cookies["access"] = str(AccessToken.for_user(self.user))

    def assert_csrf_rejected(self, response):
        """Require a structured CSRF error rather than another kind of 403."""
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "csrf_failed")
        self.assertNotIn("access", response.cookies)
        self.assertNotIn("refresh", response.cookies)

    def login(self):
        """Log in using a valid CSRF cookie/header pair and return the rotated token."""
        token = self.bootstrap()
        response = self.client.post(reverse("login"), {
            "email": self.user.email, "password": "JoinTest2026!",
        }, format="json", secure=True, **self.headers(token))
        self.assertEqual(response.status_code, 200)
        return response.data["csrfToken"]

    def test_bootstrap_issues_readable_secure_cookie_without_authentication(self):
        response = self.client.get("/api/auth/csrf/", secure=True)
        self.assertEqual(response.status_code, 200)
        cookie = response.cookies["XSRF-TOKEN"]
        self.assertFalse(cookie["httponly"])
        self.assertTrue(cookie["secure"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(cookie["path"], "/")
        self.assertTrue(response.data["csrfToken"])
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("Cookie", response["Vary"])
        self.assertNotIn("access", response.cookies)
        self.assertNotIn("refresh", response.cookies)
        self.assertEqual(User.objects.count(), 1)

    def test_bootstrap_works_with_an_invalid_access_cookie(self):
        self.client.cookies["access"] = "invalid"
        self.bootstrap()

    def test_anonymous_auth_posts_require_csrf_before_any_side_effects(self):
        cases = (
            ("sign-up", {"full_name": "New User", "email": "new@example.invalid",
                         "password": "JoinTest2026!", "confirm_password": "JoinTest2026!",
                         "privacy_policy": True}),
            ("login", {"email": self.user.email, "password": "JoinTest2026!"}),
            ("guest-login", {}), ("refresh", {}), ("logout", {}),
            ("token_obtain_pair", {"email": self.user.email, "password": "JoinTest2026!"}),
        )
        for name, payload in cases:
            with self.subTest(endpoint=name):
                response = self.client.post(reverse(name), payload, format="json", secure=True,
                                            HTTP_ORIGIN="https://testserver")
                self.assert_csrf_rejected(response)
                self.assertEqual(User.objects.count(), 1)
                self.assertEqual(Contact.objects.count(), 1)

    def test_cookie_without_header_is_rejected(self):
        self.bootstrap()
        response = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                    HTTP_ORIGIN="https://testserver")
        self.assert_csrf_rejected(response)

    def test_header_without_cookie_is_rejected(self):
        token = self.bootstrap()
        del self.client.cookies[settings.CSRF_COOKIE_NAME]
        response = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                    **self.headers(token))
        self.assert_csrf_rejected(response)

    def test_malformed_and_mismatched_headers_are_rejected(self):
        self.bootstrap()
        other_token = self.bootstrap(APIClient(enforce_csrf_checks=True))
        for token in ("invalid", other_token):
            with self.subTest(token_type="malformed" if token == "invalid" else "mismatched"):
                response = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                            **self.headers(token))
                self.assert_csrf_rejected(response)
        self.assertEqual(User.objects.count(), 1)

    def test_foreign_origin_is_rejected_even_with_a_valid_token(self):
        token = self.bootstrap()
        response = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                    **self.headers(token, "https://attacker.example"))
        self.assert_csrf_rejected(response)
        self.assertEqual(User.objects.count(), 1)

    @override_settings(CSRF_TRUSTED_ORIGINS=["https://frontend.example"])
    def test_explicitly_trusted_origin_can_use_a_valid_token(self):
        token = self.bootstrap()
        response = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                    **self.headers(token, "https://frontend.example"))
        self.assertEqual(response.status_code, 201)

    def test_https_without_origin_requires_a_valid_referer(self):
        token = self.bootstrap()
        for referer in (None, "https://attacker.example/page", "http://testserver/page"):
            with self.subTest(referer=referer):
                extra = {} if referer is None else {"HTTP_REFERER": referer}
                response = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                            HTTP_X_XSRF_TOKEN=token, **extra)
                self.assert_csrf_rejected(response)
        response = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                    HTTP_X_XSRF_TOKEN=token, HTTP_REFERER="https://testserver/login")
        self.assertEqual(response.status_code, 201)

    def test_registration_accepts_cookie_and_masked_token(self):
        token = self.bootstrap()
        response = self.client.post(reverse("sign-up"), {
            "full_name": "New User", "email": "new@example.invalid",
            "password": "JoinTest2026!", "confirm_password": "JoinTest2026!",
            "privacy_policy": True,
        }, format="json", secure=True, **self.headers(token))
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Contact.objects.filter(user__email="new@example.invalid").exists())

    def test_login_rotates_csrf_and_new_token_allows_task_writes(self):
        old_token = self.bootstrap()
        old_cookie = self.client.cookies[settings.CSRF_COOKIE_NAME].value
        response = self.client.post(reverse("login"), {
            "email": self.user.email, "password": "JoinTest2026!",
        }, format="json", secure=True, **self.headers(old_token))
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.cookies[settings.CSRF_COOKIE_NAME].value, old_cookie)
        for name in ("access", "refresh"):
            self.assertTrue(response.cookies[name]["httponly"])
        denied = self.client.patch(f"/api/tasks/{self.task.pk}/", {"title": "Denied"},
                                   format="json", secure=True, **self.headers(old_token))
        self.assert_csrf_rejected(denied)
        accepted = self.client.patch(f"/api/tasks/{self.task.pk}/", {"title": "Accepted"},
                                     format="json", secure=True,
                                     **self.headers(response.data["csrfToken"]))
        self.assertEqual(accepted.status_code, 200)
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "Accepted")

    def test_guest_login_rotates_csrf_and_preserves_httponly_auth_cookies(self):
        token = self.bootstrap()
        old_cookie = self.client.cookies[settings.CSRF_COOKIE_NAME].value
        response = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                    **self.headers(token))
        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(response.cookies[settings.CSRF_COOKIE_NAME].value, old_cookie)
        self.assertTrue(response.cookies["access"]["httponly"])
        self.assertTrue(response.cookies["refresh"]["httponly"])
        self.assertTrue(response.data["csrfToken"])

    def test_raw_cookie_value_is_accepted_as_angular_header(self):
        self.bootstrap()
        self.authenticate()
        token = self.client.cookies[settings.CSRF_COOKIE_NAME].value
        response = self.client.patch(f"/api/tasks/{self.task.pk}/", {"status": "done"},
                                     format="json", secure=True, **self.headers(token))
        self.assertEqual(response.status_code, 200)

    def test_all_task_write_methods_require_csrf_with_a_valid_access_cookie(self):
        self.authenticate()
        cases = (("post", "/api/tasks/", {"title": "New", "due_date": "2027-01-15",
                                          "category": "userStory"}),
                 ("put", f"/api/tasks/{self.task.pk}/", {"title": "Changed"}),
                 ("patch", f"/api/tasks/{self.task.pk}/", {"status": "done"}),
                 ("delete", f"/api/tasks/{self.task.pk}/", {}))
        for method, url, data in cases:
            with self.subTest(method=method):
                response = getattr(self.client, method)(url, data, format="json", secure=True,
                                                        HTTP_ORIGIN="https://testserver")
                self.assert_csrf_rejected(response)
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "Original task")
        self.assertEqual(self.task.status, "todo")
        self.assertEqual(Task.objects.count(), 1)
        self.assertTrue(Subtask.objects.filter(pk=self.subtask.pk).exists())

    def test_valid_csrf_allows_task_create_put_patch_and_delete(self):
        token = self.bootstrap()
        self.authenticate()
        payload = {"title": "New task", "due_date": "2027-01-15", "category": "userStory",
                   "assigned_to": [self.contact.pk], "subtasks": [{"title": "New step"}]}
        created = self.client.post("/api/tasks/", payload, format="json", secure=True,
                                   **self.headers(token))
        self.assertEqual(created.status_code, 201)
        url = f'/api/tasks/{created.data["id"]}/'
        payload["title"] = "Updated task"
        payload["subtasks"] = created.data["subtasks"]
        updated = self.client.put(url, payload, format="json", secure=True, **self.headers(token))
        self.assertEqual(updated.status_code, 200)
        patched = self.client.patch(url, {"status": "done"}, format="json", secure=True,
                                    **self.headers(token))
        self.assertEqual(patched.status_code, 200)
        deleted = self.client.delete(url, secure=True, **self.headers(token))
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Task.objects.filter(pk=created.data["id"]).exists())
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_contact_create_and_update_require_and_accept_csrf(self):
        self.authenticate()
        payload = {"first_name": "New", "last_name": "Contact", "email": "new@example.invalid"}
        denied = self.client.post("/api/contact/", payload, format="json", secure=True,
                                   HTTP_ORIGIN="https://testserver")
        self.assert_csrf_rejected(denied)
        denied = self.client.patch(f"/api/contact/{self.contact.pk}/", {"first_name": "Denied"},
                                   format="json", secure=True, HTTP_ORIGIN="https://testserver")
        self.assert_csrf_rejected(denied)
        self.contact.refresh_from_db()
        self.assertEqual(self.contact.first_name, "Demo")
        self.assertEqual(Contact.objects.count(), 1)
        token = self.bootstrap()
        created = self.client.post("/api/contact/", payload, format="json", secure=True,
                                   **self.headers(token))
        self.assertEqual(created.status_code, 201)
        updated = self.client.patch(f"/api/contact/{self.contact.pk}/", {"first_name": "Accepted"},
                                    format="json", secure=True, **self.headers(token))
        self.assertEqual(updated.status_code, 200)

    def test_safe_reads_and_options_do_not_require_csrf(self):
        self.authenticate()
        for path in ("/api/auth/user/", "/api/contact/", "/api/tasks/"):
            for method in ("get", "head", "options"):
                with self.subTest(path=path, method=method):
                    response = getattr(self.client, method)(path, secure=True)
                    self.assertEqual(response.status_code, 200)

    def test_refresh_requires_csrf_without_consuming_the_refresh_token(self):
        token = self.login()
        refresh = self.client.cookies["refresh"].value
        denied = self.client.post(reverse("refresh"), {}, format="json", secure=True,
                                   HTTP_ORIGIN="https://testserver")
        self.assert_csrf_rejected(denied)
        RefreshToken(refresh)
        access = AccessToken.for_user(self.user)
        access.set_exp(from_time=timezone.now() - timedelta(hours=1), lifetime=timedelta(seconds=1))
        self.client.cookies["access"] = str(access)
        accepted = self.client.post(reverse("refresh"), {}, format="json", secure=True,
                                    **self.headers(token))
        self.assertEqual(accepted.status_code, 200)
        self.assertNotEqual(accepted.cookies["refresh"].value, refresh)
        self.assertEqual(str(AccessToken(accepted.cookies["access"].value)[api_settings.USER_ID_CLAIM]),
                         str(self.user.pk))

    def test_guest_logout_requires_csrf_before_deleting_the_account(self):
        token = self.bootstrap()
        login = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                 **self.headers(token))
        self.assertEqual(login.status_code, 201)
        guest_id = AccessToken(login.cookies["access"].value)[api_settings.USER_ID_CLAIM]
        denied = self.client.post(reverse("logout"), {}, format="json", secure=True,
                                   HTTP_ORIGIN="https://testserver")
        self.assert_csrf_rejected(denied)
        self.assertTrue(User.objects.filter(pk=guest_id).exists())
        accepted = self.client.post(reverse("logout"), {}, format="json", secure=True,
                                    **self.headers(login.data["csrfToken"]))
        self.assertEqual(accepted.status_code, 200)
        self.assertFalse(User.objects.filter(pk=guest_id).exists())
        self.assertEqual(Contact.objects.count(), 1)

    def test_csrf_is_required_even_after_auth_cookies_expire(self):
        token = self.bootstrap()
        self.client.cookies["access"] = "expired"
        response = self.client.post(reverse("logout"), {}, format="json", secure=True,
                                    **self.headers(token))
        self.assertEqual(response.status_code, 200)

    def test_public_registration_ignores_stale_access_cookie_but_requires_csrf(self):
        """Allow registration with an expired login without bypassing CSRF checks."""
        self.client.cookies["access"] = "expired"
        data = {
            "full_name": "New Person", "email": "new-person@example.invalid",
            "password": "JoinTest2026!", "confirm_password": "JoinTest2026!",
            "privacy_policy": True,
        }
        denied = self.client.post(reverse("sign-up"), data, format="json", secure=True,
                                  HTTP_ORIGIN="https://testserver")
        self.assert_csrf_rejected(denied)
        self.assertFalse(User.objects.filter(email=data["email"]).exists())
        token = self.bootstrap()
        accepted = self.client.post(reverse("sign-up"), data, format="json", secure=True,
                                    **self.headers(token))
        self.assertEqual(accepted.status_code, 201)
        self.assertTrue(Contact.objects.filter(user__email=data["email"]).exists())

    def test_public_guest_login_ignores_stale_access_cookie(self):
        """Create a fresh guest even when a previous access cookie is invalid."""
        self.client.cookies["access"] = "expired"
        token = self.bootstrap()
        response = self.client.post(reverse("guest-login"), {}, format="json", secure=True,
                                    **self.headers(token))
        self.assertEqual(response.status_code, 201)
        profile = self.client.get(reverse("current-user"), secure=True)
        self.assertEqual(profile.status_code, 200)
        self.assertTrue(profile.data["is_guest"])

    def test_admin_keeps_djangos_default_csrf_protection(self):
        response = self.client.post("/admin/login/", {"username": "test", "password": "test"},
                                    secure=True, HTTP_ORIGIN="https://testserver")
        self.assertEqual(response.status_code, 403)
        self.assertIn("text/html", response["Content-Type"])
