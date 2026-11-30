from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from users.models import User
from .models import Service


class ServiceAPITests(APITestCase):

    def setUp(self):
        self.master = User.objects.create_user(
            email="master@example.com",
            password="TestPassword123!",
            name="Вікторія",
            last_name="Майстер",
            phone="+380501234567",
            role=User.Role.MASTER
        )

        self.client_user = User.objects.create_user(
            email="client@example.com",
            password="TestPassword123!",
            name="Олена",
            last_name="Клієнт",
            phone="+380931234567",
            role=User.Role.CLIENT
        )

        self.service = Service.objects.create(
            master=self.master,
            name="Манікюр",
            description="Класичний манікюр",
            price=Decimal("500.00"),
            duration_minutes=60,
            is_active=True
        )

        self.inactive_service = Service.objects.create(
            master=self.master,
            name="Педикюр",
            description="Догляд за стопами",
            price=Decimal("700.00"),
            duration_minutes=90,
            is_active=False
        )

    def test_public_list_contains_only_active_services(self):
        response = self.client.get(
            reverse("services-list")
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["name"], "Манікюр")

    def test_master_sees_all_own_services(self):
        self.client.force_authenticate(user=self.master)

        response = self.client.get(
            reverse("services-master-list")
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_master_can_create_service(self):
        self.client.force_authenticate(user=self.master)

        response = self.client.post(
            reverse("services-create"),
            {
                "name": "Корекція брів",
                "description": "Оформлення форми брів",
                "price": "400.00",
                "duration_minutes": 40,
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        service = Service.objects.get(name="Корекція брів")
        self.assertEqual(service.master, self.master)

    def test_master_can_update_service(self):
        self.client.force_authenticate(user=self.master)

        response = self.client.patch(
            reverse(
                "services-update",
                kwargs={"service_id": self.service.id}
            ),
            {"price": "550.00"},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.service.refresh_from_db()
        self.assertEqual(self.service.price, Decimal("550.00"))

    def test_master_can_deactivate_service(self):
        self.client.force_authenticate(user=self.master)

        response = self.client.post(
            reverse(
                "services-deactivate",
                kwargs={"service_id": self.service.id}
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.service.refresh_from_db()
        self.assertFalse(self.service.is_active)
        public_response = self.client.get(
            reverse("services-list")
        )
        self.assertEqual(len(public_response.data), 0)

    def test_master_can_activate_service(self):
        self.client.force_authenticate(user=self.master)

        response = self.client.post(
            reverse(
                "services-activate",
                kwargs={"service_id": self.inactive_service.id}
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.inactive_service.refresh_from_db()
        self.assertTrue(self.inactive_service.is_active)

    def test_client_cannot_update_service(self):
        self.client.force_authenticate(user=self.client_user)

        response = self.client.patch(
            reverse(
                "services-update",
                kwargs={"service_id": self.service.id}
            ),
            {"price": "100.00"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_anonymous_user_cannot_create_service(self):
        response = self.client.post(
            reverse("services-create"),
            {
                "name": "Нова послуга",
                "description": "Опис",
                "price": "400.00",
                "duration_minutes": 60,
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_invalid_price_is_rejected(self):
        self.client.force_authenticate(user=self.master)

        response = self.client.patch(
            reverse(
                "services-update",
                kwargs={"service_id": self.service.id}
            ),
            {"price": "-100.00"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )
