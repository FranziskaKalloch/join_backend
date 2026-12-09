from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from tasks_app.models import Task
from .models import Contact


class ContactEndpointTests(APITestCase):
    """Verify shared demo contacts and the absence of permanent deletion."""

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            email="user@example.invalid", password="JoinTest2026!",
            first_name="Demo", last_name="User",
        )
        cls.contact = Contact.objects.create(
            user=cls.user, first_name="Demo", last_name="User", email=cls.user.email,
        )
        cls.other_contact = Contact.objects.create(
            first_name="Other", last_name="Contact", email="other@example.invalid",
            phone="123456789",
        )

    def setUp(self):
        self.client.cookies["access"] = str(AccessToken.for_user(self.user))
        self.detail_url = reverse("update-contact", kwargs={"id": self.contact.pk})

    def test_list_returns_linked_and_unlinked_demo_contacts(self):
        response = self.client.get(reverse("contact-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        contacts = {item["id"]: item for item in response.data}
        self.assertEqual(set(contacts), {self.contact.pk, self.other_contact.pk})
        self.assertEqual(contacts[self.contact.pk]["user_id"], self.user.pk)
        self.assertIsNone(contacts[self.other_contact.pk]["user_id"])

    def test_create_contact_without_an_account_or_phone(self):
        response = self.client.post(reverse("contact-list"), {
            "first_name": "New", "last_name": "Contact", "email": "new@example.invalid",
            "user_id": self.user.pk,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        contact = Contact.objects.get(pk=response.data["id"])
        self.assertIsNone(contact.user_id)
        self.assertEqual(contact.phone, "")
        contact.full_clean()

    def test_patch_updates_contact_but_cannot_reassign_its_user(self):
        response = self.client.patch(self.detail_url, {
            "first_name": "Updated", "user_id": None,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.contact.refresh_from_db()
        self.assertEqual(self.contact.first_name, "Updated")
        self.assertEqual(self.contact.user_id, self.user.pk)
        self.assertEqual(self.contact.email, self.user.email)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Demo")

    def test_duplicate_email_is_rejected_without_changes(self):
        response = self.client.patch(self.detail_url, {"email": self.other_contact.email},
                                     format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.contact.refresh_from_db()
        self.assertEqual(self.contact.email, self.user.email)

    def test_invalid_contact_fields_are_rejected(self):
        for fields in ({"first_name": ""}, {"email": "invalid"}, {"phone": "letters"}):
            with self.subTest(fields=fields):
                response = self.client.patch(self.detail_url, fields, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.contact.refresh_from_db()
        self.assertEqual(self.contact.first_name, "Demo")

    def test_delete_is_not_allowed_and_preserves_contact_user_and_assignments(self):
        task = Task.objects.create(title="Demo", due_date="2027-01-15", category="userStory")
        task.assigned_to.add(self.contact)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(Contact.objects.filter(pk=self.contact.pk).exists())
        self.assertTrue(get_user_model().objects.filter(pk=self.user.pk).exists())
        self.assertEqual(list(task.assigned_to.all()), [self.contact])
        reloaded = self.client.get(reverse("contact-list"))
        self.assertIn(self.contact.pk, [item["id"] for item in reloaded.data])

    def test_contact_endpoints_require_authentication(self):
        self.client.cookies.clear()
        for method, url in (("get", reverse("contact-list")), ("post", reverse("contact-list")),
                            ("get", self.detail_url), ("patch", self.detail_url)):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url)
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_missing_contact_returns_404(self):
        response = self.client.get(reverse("update-contact", kwargs={"id": self.other_contact.pk + 1000}))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_guest_sees_the_same_contacts_without_creating_a_guest_contact(self):
        self.client.cookies.clear()
        login = self.client.post(reverse("guest-login"), {}, format="json", secure=True)
        self.assertEqual(login.status_code, status.HTTP_201_CREATED)
        response = self.client.get(reverse("contact-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual({item["id"] for item in response.data},
                         {self.contact.pk, self.other_contact.pk})
        self.client.post(reverse("logout"), {}, format="json", secure=True)
        self.assertEqual(Contact.objects.count(), 2)
