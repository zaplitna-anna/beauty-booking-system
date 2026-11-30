from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import User


class UserAPITests(APITestCase):

    def setUp(self):
        self.client_user = User.objects.create_user(
            email="client@example.com",
            password="SecurePass123!",
            name="Олена",
            last_name="Клієнт",
            phone="+380501234567",
            role=User.Role.CLIENT
        )

        self.master = User.objects.create_user(
            email="master@example.com",
            password="SecurePass123!",
            name="Вікторія",
            last_name="Майстер",
            phone="+380671234567",
            role=User.Role.MASTER
        )

    def test_registration_creates_client(self):
        response = self.client.post(
            reverse("users-register"),
            {
                "name": "Марія",
                "last_name": "Тестова",
                "email": "maria@example.com",
                "phone": "+380931234567",
                "password": "SecurePass123!",
                "role": "MASTER"
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        user = User.objects.get(
            email="maria@example.com"
        )

        self.assertEqual(
            user.role,
            User.Role.CLIENT
        )

    def test_login_returns_token(self):
        response = self.client.post(
            reverse("users-login"),
            {
                "email": "client@example.com",
                "password": "SecurePass123!"
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertIn("token", response.data)
        self.assertEqual(
            response.data["role"],
            User.Role.CLIENT
        )

    def test_invalid_login(self):
        response = self.client.post(
            reverse("users-login"),
            {
                "email": "client@example.com",
                "password": "WrongPassword123!"
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_current_user_requires_authentication(self):
        response = self.client.get(
            reverse("users-me")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_client_can_access_client_panel(self):
        self.client.force_authenticate(
            user=self.client_user
        )

        response = self.client.get(
            reverse("client-access")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_client_cannot_access_master_panel(self):
        self.client.force_authenticate(
            user=self.client_user
        )

        response = self.client.get(
            reverse("master-access")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_master_can_access_master_panel(self):
        self.client.force_authenticate(
            user=self.master
        )

        response = self.client.get(
            reverse("master-access")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_master_cannot_access_client_panel(self):
        self.client.force_authenticate(
            user=self.master
        )

        response = self.client.get(
            reverse("client-access")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )
    def test_logout_invalidates_token(self):
        token = Token.objects.create(
            user=self.client_user
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {token.key}"
        )

        response = self.client.post(
            reverse("users-logout")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertFalse(
            Token.objects.filter(
                user=self.client_user
            ).exists()
        )

        response = self.client.get(
            reverse("users-me")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )
