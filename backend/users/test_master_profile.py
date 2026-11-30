import io
import tempfile
from pathlib import Path

from django.db import IntegrityError, transaction
from django.test import override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from users.models import User


PROFILE_URL = "/api/users/master-profile/"


def make_png(filename="master.png", *, oversized=False):
    """Справжнє PNG-зображення для перевірки завантаження."""
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), color=(100, 50, 150)).save(buffer, format="PNG")
    data = buffer.getvalue()
    if oversized:
        data += b"x" * (5 * 1024 * 1024)
    return SimpleUploadedFile(filename, data, content_type="image/png")


class MasterProfileAPITests(APITestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        media_override.enable()
        self.addCleanup(media_override.disable)

        self.master = User.objects.create_user(
            email="master.qa@example.com",
            password="StrongTestPassword123!",
            name="Вікторія",
            last_name="Тестова",
            phone="+380671234567",
            role=User.Role.MASTER,
        )
        self.customer = User.objects.create_user(
            email="client.qa@example.com",
            password="StrongTestPassword123!",
            name="Клієнт",
            last_name="Тестовий",
            phone="+380671234568",
            role=User.Role.CLIENT,
        )
        self.master_token = Token.objects.create(user=self.master)
        self.client_token = Token.objects.create(user=self.customer)

    def authorize(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_public_profile_is_accessible_without_token(self):
        response = self.client.get(PROFILE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Вікторія")
        self.assertEqual(response.data["last_name"], "Тестова")
        self.assertIsNone(response.data["photo_url"])
        self.assertEqual(
            set(response.data.keys()),
            {"name", "last_name", "specialization", "about", "experience_years", "photo_url"},
        )

    def test_public_profile_never_exposes_private_fields(self):
        response = self.client.get(PROFILE_URL)
        for field in ("email", "phone", "password", "role", "is_staff", "is_superuser"):
            self.assertNotIn(field, response.data)

    def test_anonymous_user_cannot_update_profile(self):
        response = self.client.patch(PROFILE_URL, {"about": "Стороння зміна"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.master.refresh_from_db()
        self.assertEqual(self.master.about, "")

    def test_client_cannot_update_master_profile(self):
        self.authorize(self.client_token)
        response = self.client.patch(PROFILE_URL, {"about": "Чужа зміна"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.master.refresh_from_db()
        self.assertEqual(self.master.about, "")

    def test_master_can_edit_profile(self):
        self.authorize(self.master_token)
        response = self.client.patch(
            PROFILE_URL,
            {
                "name": "Нове ім'я",
                "last_name": "Нове прізвище",
                "specialization": "Майстер манікюру",
                "about": "Досвідчений майстер.",
                "experience_years": 5,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.master.refresh_from_db()
        self.assertEqual(self.master.specialization, "Майстер манікюру")
        self.assertEqual(self.master.experience_years, 5)
        self.assertEqual(response.data["about"], "Досвідчений майстер.")

    def test_patch_preserves_fields_not_sent(self):
        self.master.about = "Початковий опис"
        self.master.save(update_fields=["about"])
        self.authorize(self.master_token)
        response = self.client.patch(PROFILE_URL, {"specialization": "Бровіст"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.master.refresh_from_db()
        self.assertEqual(self.master.about, "Початковий опис")
        self.assertEqual(self.master.specialization, "Бровіст")

    def test_profile_endpoint_does_not_allow_privilege_escalation(self):
        self.authorize(self.master_token)
        old_email = self.master.email
        old_password = self.master.password
        response = self.client.patch(
            PROFILE_URL,
            {"role": "CLIENT", "email": "attacker@example.com", "is_staff": True,
             "password": "new-plaintext-password", "about": "Оновлений опис"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.master.refresh_from_db()
        self.assertEqual(self.master.role, User.Role.MASTER)
        self.assertEqual(self.master.email, old_email)
        self.assertEqual(self.master.password, old_password)
        self.assertFalse(self.master.is_staff)

    def test_negative_or_excessive_experience_is_rejected(self):
        self.authorize(self.master_token)
        for value in (-1, 81):
            with self.subTest(experience_years=value):
                response = self.client.patch(
                    PROFILE_URL, {"experience_years": value}, format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_image_is_rejected(self):
        self.authorize(self.master_token)
        fake = SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")
        response = self.client.patch(PROFILE_URL, {"photo": fake}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_image_larger_than_five_megabytes_is_rejected(self):
        self.authorize(self.master_token)
        response = self.client.patch(
            PROFILE_URL, {"photo": make_png(oversized=True)}, format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_master_can_upload_photo_and_public_api_returns_url(self):
        self.authorize(self.master_token)
        response = self.client.patch(
            PROFILE_URL, {"photo": make_png()}, format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.master.refresh_from_db()
        self.assertTrue(self.master.photo.name.startswith("masters/"))
        self.assertTrue(Path(self.master.photo.path).exists())
        self.assertIn("/media/masters/", response.data["photo_url"])
        self.client.credentials()
        response = self.client.get(PROFILE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("/media/masters/", response.data["photo_url"])

    def test_master_can_clear_photo(self):
        self.authorize(self.master_token)
        first = self.client.patch(
            PROFILE_URL, {"photo": make_png()}, format="multipart"
        )
        self.assertEqual(first.status_code, status.HTTP_200_OK, first.data)
        self.master.refresh_from_db()
        old_path = Path(self.master.photo.path)
        self.assertTrue(old_path.exists())

        response = self.client.patch(PROFILE_URL, {"photo": None}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.master.refresh_from_db()
        self.assertFalse(self.master.photo)
        self.assertIsNone(response.data["photo_url"])
        self.assertFalse(old_path.exists())

    def test_no_active_master_returns_404(self):
        self.master.is_active = False
        self.master.save(update_fields=["is_active"])
        response = self.client.get(PROFILE_URL)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_database_allows_only_one_master(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    email="second.master@example.com",
                    password="StrongTestPassword123!",
                    name="Інший",
                    last_name="Майстер",
                    phone="+380671234569",
                    role=User.Role.MASTER,
                )
        self.assertEqual(User.objects.filter(role=User.Role.MASTER).count(), 1)
