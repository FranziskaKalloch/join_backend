from django.contrib.auth import get_user_model
from rest_framework import serializers, status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from contact_app.models import Contact
from .api.serializers import TaskDetailSerializer
from .models import Subtask, Task


class TaskTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(
            email="tasks@example.invalid", password="JoinTest2026!",
            first_name="Lisa", last_name="Meier",
        )
        cls.guest = User.objects.create_user(
            email="guest-tasks@example.invalid", password="JoinTest2026!",
            first_name="Guest", last_name="User", is_guest=True,
        )
        cls.contact = Contact.objects.create(
            user=cls.user, first_name="Lisa", last_name="Meier",
            email=cls.user.email, phone="123456789",
        )
        cls.guest_contact = Contact.objects.create(
            user=cls.guest, first_name="Guest", last_name="User",
            email=cls.guest.email, phone="123456789",
        )
        cls.unlinked_contact = Contact.objects.create(
            first_name="Unlinked", last_name="Contact",
            email="unlinked@example.invalid", phone="123456789",
        )
        cls.task = Task.objects.create(
            title="Original task", description="Original description",
            due_date="2027-01-15", category="technicalTask",
        )
        cls.task.assigned_to.add(cls.contact)
        cls.subtask = Subtask.objects.create(task=cls.task, title="First step")
        cls.other_task = Task.objects.create(
            title="Other task", due_date="2027-01-16", category="userStory",
        )
        cls.foreign_subtask = Subtask.objects.create(
            task=cls.other_task, title="Other step",
        )

    def setUp(self):
        # Exercise the real cookie authenticator instead of force_authenticate.
        self.client.cookies["access"] = str(AccessToken.for_user(self.user))
        self.detail_url = f"/api/tasks/{self.task.pk}/"

    def create_payload(self):
        return {
            "title": "New task", "description": "New description",
            "due_date": "2027-01-20", "category": "userStory",
            "assigned_to": [self.contact.pk],
            "subtasks": [{"title": "New step"}],
        }


class TaskEndpointTests(TaskTestCase):
    """Exercise the public URLs, authentication, and persisted task changes."""

    def test_list_returns_tasks_with_contacts_and_nested_subtasks(self):
        response = self.client.get("/api/tasks/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual({item["id"] for item in response.data},
                         {self.task.pk, self.other_task.pk})
        item = next(item for item in response.data if item["id"] == self.task.pk)
        self.assertEqual(item["assigned_to"], [self.contact.pk])
        self.assertEqual(item["subtasks"], [{
            "id": self.subtask.pk, "title": "First step", "done": False,
        }])
        self.assertEqual(item["status"], "todo")

    def test_detail_returns_requested_task(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.task.pk)
        self.assertEqual(response.data["subtasks"][0]["id"], self.subtask.pk)

    def test_create_persists_task_assignments_and_subtasks(self):
        response = self.client.post("/api/tasks/", self.create_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        task = Task.objects.get(title="New task")
        self.assertEqual(list(task.assigned_to.all()), [self.contact])
        self.assertEqual(task.status, "todo")
        self.assertEqual(task.priority, "medium")
        self.assertEqual(list(task.subtasks.values("title", "done")),
                         [{"title": "New step", "done": False}])

    def test_create_rejects_missing_required_fields_without_writes(self):
        before = Task.objects.count()
        response = self.client.post("/api/tasks/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue({"title", "due_date", "category"}.issubset(response.data))
        self.assertEqual(Task.objects.count(), before)

    def test_patch_updates_status_and_preserves_omitted_fields(self):
        response = self.client.patch(self.detail_url, {"status": "inProgress"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "inProgress")
        self.assertEqual(self.task.title, "Original task")
        self.assertEqual(list(self.task.assigned_to.all()), [self.contact])

    def test_patch_updates_subtask_completion_and_title(self):
        response = self.client.patch(self.detail_url, {"subtasks": [{
            "id": self.subtask.pk, "done": True, "title": "Changed title",
        }]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.subtask.refresh_from_db()
        self.assertTrue(self.subtask.done)
        self.assertEqual(self.subtask.title, "Changed title")

    def test_patch_without_subtasks_preserves_all_existing_subtasks(self):
        second = Subtask.objects.create(task=self.task, title="Second step", done=True)
        response = self.client.patch(self.detail_url, {"title": "Renamed task"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(list(self.task.subtasks.order_by("id").values("id", "title", "done")), [
            {"id": self.subtask.pk, "title": "First step", "done": False},
            {"id": second.pk, "title": "Second step", "done": True},
        ])

    def test_patch_subtask_title_preserves_omitted_done(self):
        self.subtask.done = True
        self.subtask.save()
        response = self.client.patch(self.detail_url, {"subtasks": [{
            "id": self.subtask.pk, "title": "Renamed step",
        }]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.subtask.refresh_from_db()
        self.assertEqual(self.subtask.title, "Renamed step")
        self.assertTrue(self.subtask.done)

    def test_patch_creates_subtasks_with_generated_ids_and_completion_states(self):
        response = self.client.patch(self.detail_url, {"subtasks": [
            {"id": self.subtask.pk},
            {"title": "New open step"},
            {"title": "New completed step", "done": True},
        ]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.task.subtasks.count(), 3)
        for title, done in (("New open step", False), ("New completed step", True)):
            with self.subTest(title=title):
                created = self.task.subtasks.get(title=title)
                self.assertEqual(created.done, done)
                self.assertNotEqual(created.pk, self.subtask.pk)
                self.assertIn({"id": created.pk, "title": title, "done": done},
                              response.data["subtasks"])
        self.assertTrue(Subtask.objects.filter(pk=self.subtask.pk).exists())

    def test_patch_creates_updates_and_deletes_subtasks_in_one_request(self):
        removed = Subtask.objects.create(task=self.task, title="Remove this step")
        response = self.client.patch(self.detail_url, {"subtasks": [
            {"title": "Added step"},
            {"id": self.subtask.pk, "title": "Renamed step", "done": True},
        ]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Subtask.objects.filter(pk=removed.pk).exists())
        self.subtask.refresh_from_db()
        self.assertEqual(self.subtask.title, "Renamed step")
        self.assertTrue(self.subtask.done)
        self.assertEqual(set(self.task.subtasks.values_list("title", flat=True)),
                         {"Added step", "Renamed step"})
        self.assertEqual({item["id"] for item in response.data["subtasks"]},
                         set(self.task.subtasks.values_list("id", flat=True)))
        self.assertTrue(Subtask.objects.filter(pk=self.foreign_subtask.pk).exists())

    def test_patch_empty_subtasks_deletes_all_and_preserves_other_tasks(self):
        Subtask.objects.create(task=self.task, title="Another step")
        response = self.client.patch(self.detail_url, {"subtasks": []}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["subtasks"], [])
        self.assertFalse(self.task.subtasks.exists())
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())
        self.assertTrue(Subtask.objects.filter(pk=self.foreign_subtask.pk).exists())

    def test_patch_rejects_invalid_subtask_fields_without_writes(self):
        invalid_entries = [
            {"title": ""}, {"title": "   "}, {"title": None},
            {"title": "x" * 256}, {"title": "New step", "done": "invalid"},
            {"id": self.subtask.pk, "title": ""},
            {"id": "invalid", "title": "New step"},
        ]
        for entry in invalid_entries:
            with self.subTest(entry=entry):
                response = self.client.patch(self.detail_url, {
                    "title": "Must roll back", "subtasks": [entry],
                }, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("subtasks", response.data)
                self.assert_rollback()
                self.assertEqual(Subtask.objects.count(), 2)

    def test_patch_missing_title_for_new_subtask_rolls_back_prior_writes(self):
        self.assert_subtask_failure_rolls_back({"done": True})

    def test_patch_unknown_subtask_id_rolls_back_prior_writes(self):
        unknown_id = max(self.subtask.pk, self.foreign_subtask.pk) + 1000
        self.assert_subtask_failure_rolls_back({"id": unknown_id, "title": "Unknown"})

    def test_patch_foreign_subtask_id_rolls_back_creates_updates_and_assignments(self):
        self.assert_subtask_failure_rolls_back({"id": self.foreign_subtask.pk, "done": True})

    def assert_subtask_failure_rolls_back(self, invalid_entry):
        """Verify that a late error restores task fields and the entire subtask list."""
        omitted = Subtask.objects.create(task=self.task, title="Must remain")
        response = self.client.patch(self.detail_url, {
            "title": "Must roll back", "assigned_to": [],
            "subtasks": [
                {"id": self.subtask.pk, "title": "Must roll back", "done": True},
                {"title": "Must not survive"},
                invalid_entry,
            ],
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("subtasks", response.data)
        self.assert_rollback()
        self.subtask.refresh_from_db()
        self.assertEqual(self.subtask.title, "First step")
        self.assertEqual(set(self.task.subtasks.values_list("id", flat=True)),
                         {self.subtask.pk, omitted.pk})
        self.assertEqual(Subtask.objects.count(), 3)
        self.assertFalse(Subtask.objects.filter(title="Must not survive").exists())

    def test_patch_can_clear_assignments(self):
        response = self.client.patch(self.detail_url, {"assigned_to": []}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(self.task.assigned_to.exists())

    def test_delete_removes_task_and_its_subtasks_only(self):
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b"")
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())
        self.assertFalse(Subtask.objects.filter(pk=self.subtask.pk).exists())
        self.assertTrue(Task.objects.filter(pk=self.other_task.pk).exists())
        self.assertTrue(Subtask.objects.filter(pk=self.foreign_subtask.pk).exists())

    def test_missing_task_returns_404_for_detail_methods(self):
        url = f"/api/tasks/{max(self.task.pk, self.other_task.pk) + 1000}/"
        for method in ("get", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url)
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
                # A missing route must not count as a successful object lookup test.
                self.assertTrue(hasattr(response, "data"))

    def test_endpoints_require_authentication(self):
        self.client.cookies.clear()
        cases = (("get", "/api/tasks/"), ("post", "/api/tasks/"),
                 ("get", self.detail_url), ("patch", self.detail_url),
                 ("delete", self.detail_url))
        for method, url in cases:
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url)
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_invalid_access_cookie_is_rejected(self):
        self.client.cookies["access"] = "invalid-token"
        response = self.client.get("/api/tasks/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patch_rejects_invalid_status_without_changes(self):
        response = self.client.patch(self.detail_url, {"status": "invalid"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "todo")

    def test_all_demo_contacts_can_be_assigned_on_create_and_patch(self):
        for contact in (self.contact, self.guest_contact, self.unlinked_contact):
            for method in ("post", "patch"):
                with self.subTest(contact=contact.pk, method=method):
                    payload = self.create_payload() if method == "post" else {}
                    payload["assigned_to"] = [contact.pk]
                    url = "/api/tasks/" if method == "post" else self.detail_url
                    response = getattr(self.client, method)(url, payload, format="json")
                    expected = status.HTTP_201_CREATED if method == "post" else status.HTTP_200_OK
                    self.assertEqual(response.status_code, expected)
                    task = Task.objects.get(pk=response.data["id"])
                    self.assertEqual(list(task.assigned_to.all()), [contact])

    def test_unknown_contact_is_rejected_on_create_and_patch(self):
        unknown_id = max(self.contact.pk, self.guest_contact.pk, self.unlinked_contact.pk) + 1000
        for method in ("post", "patch"):
            with self.subTest(method=method):
                payload = self.create_payload() if method == "post" else {"title": "Must not save"}
                payload["assigned_to"] = [unknown_id]
                before = Task.objects.count()
                url = "/api/tasks/" if method == "post" else self.detail_url
                response = getattr(self.client, method)(url, payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("assigned_to", response.data)
                self.assertEqual(Task.objects.count(), before)
                self.task.refresh_from_db()
                self.assertEqual(self.task.title, "Original task")
                self.assertEqual(list(self.task.assigned_to.all()), [self.contact])

    def test_guest_can_assign_an_unlinked_contact_in_the_shared_demo(self):
        self.client.cookies["access"] = str(AccessToken.for_user(self.guest))
        response = self.client.patch(self.detail_url, {
            "assigned_to": [self.unlinked_contact.pk],
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(list(self.task.assigned_to.all()), [self.unlinked_contact])

    def test_patch_foreign_subtask_rolls_back_all_changes(self):
        response = self.client.patch(self.detail_url, {
            "title": "Must roll back", "assigned_to": [],
            "subtasks": [{"id": self.subtask.pk, "done": True},
                         {"id": self.foreign_subtask.pk, "done": True}],
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("subtasks", response.data)
        self.assert_rollback()

    def assert_rollback(self):
        self.task.refresh_from_db()
        self.subtask.refresh_from_db()
        self.foreign_subtask.refresh_from_db()
        self.assertEqual(self.task.title, "Original task")
        self.assertEqual(list(self.task.assigned_to.all()), [self.contact])
        self.assertFalse(self.subtask.done)
        self.assertFalse(self.foreign_subtask.done)


class TaskDetailSerializerTests(TaskTestCase):
    """Verify task and nested subtask update rules independently of the views."""

    def test_partial_update_preserves_omitted_fields(self):
        serializer = TaskDetailSerializer(self.task, data={"status": "done"}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "done")
        self.assertEqual(self.task.title, "Original task")
        self.assertEqual(list(self.task.assigned_to.all()), [self.contact])

    def test_clear_assignments(self):
        serializer = TaskDetailSerializer(self.task, data={"assigned_to": []}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.assertFalse(self.task.assigned_to.exists())

    def test_accepts_guest_and_unlinked_contacts(self):
        serializer = TaskDetailSerializer(self.task, data={
            "assigned_to": [self.guest_contact.pk, self.unlinked_contact.pk],
        }, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.assertEqual(set(self.task.assigned_to.values_list("id", flat=True)),
                         {self.guest_contact.pk, self.unlinked_contact.pk})

    def test_subtask_completion_can_be_set_and_cleared_while_preserving_omitted_title(self):
        for done in (True, False):
            serializer = TaskDetailSerializer(self.task, data={"subtasks": [{
                "id": self.subtask.pk, "done": done,
            }]}, partial=True)
            self.assertTrue(serializer.is_valid(), serializer.errors)
            serializer.save()
            self.subtask.refresh_from_db()
            self.assertEqual(self.subtask.done, done)
            self.assertEqual(self.subtask.title, "First step")

    def test_new_subtask_without_title_is_rejected(self):
        serializer = TaskDetailSerializer(
            self.task, data={"subtasks": [{"done": True}]}, partial=True,
        )
        if serializer.is_valid():
            with self.assertRaises(serializers.ValidationError):
                serializer.save()
        else:
            self.assertIn("subtasks", serializer.errors)
        self.subtask.refresh_from_db()
        self.assertFalse(self.subtask.done)

    def test_foreign_subtask_rolls_back_task_assignments_and_prior_subtask_updates(self):
        serializer = TaskDetailSerializer(self.task, data={
            "title": "Must roll back", "assigned_to": [],
            "subtasks": [{"id": self.subtask.pk, "done": True},
                         {"id": self.foreign_subtask.pk, "done": True}],
        }, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        with self.assertRaises(serializers.ValidationError):
            serializer.save()
        self.task.refresh_from_db()
        self.subtask.refresh_from_db()
        self.foreign_subtask.refresh_from_db()
        self.assertEqual(self.task.title, "Original task")
        self.assertEqual(list(self.task.assigned_to.all()), [self.contact])
        self.assertFalse(self.subtask.done)
        self.assertFalse(self.foreign_subtask.done)

    def test_empty_subtask_list_deletes_only_this_tasks_subtasks(self):
        serializer = TaskDetailSerializer(self.task, data={"subtasks": []}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.assertFalse(self.task.subtasks.exists())
        self.assertTrue(Subtask.objects.filter(pk=self.foreign_subtask.pk).exists())
