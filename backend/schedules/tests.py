from datetime import timedelta, time

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from bookings.models import Booking
from services.models import Service
from users.models import User

from .models import WeeklySchedule, WorkSchedule


class ScheduleAPITests(APITestCase):
    def setUp(self):
        self.master = User.objects.create_user(
            email="master-schedule@example.com",
            password="TestPassword123!",
            name="Майстер",
            last_name="Тестова",
            phone="+380501234567",
            role=User.Role.MASTER,
        )
        self.client_user = User.objects.create_user(
            email="client-schedule@example.com",
            password="TestPassword123!",
            name="Клієнт",
            last_name="Тестовий",
            phone="+380671234567",
            role=User.Role.CLIENT,
        )
        self.service = Service.objects.create(
            master=self.master,
            name="Манікюр",
            description="Тестова послуга",
            price="500.00",
            duration_minutes=60,
            is_active=True,
        )
        self.target_date = timezone.localdate() + timedelta(days=14)
        self.weekday = self.target_date.weekday()
        self.weekly_url = reverse(
            "weekly-schedule-day", kwargs={"weekday": self.weekday}
        )
        self.client.force_authenticate(user=self.master)

    def _weekly(self, intervals):
        return self.client.put(
            self.weekly_url, {"intervals": intervals}, format="json"
        )

    def test_weekly_schedule_and_date_override(self):
        response = self._weekly([
            {"start_time": "10:00", "end_time": "18:00"}
        ])
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(WeeklySchedule.objects.count(), 1)

        date_url = reverse("master-schedule")
        response = self.client.get(date_url, {"date": self.target_date.isoformat()})
        self.assertEqual(response.data["source"], "weekly")
        self.assertEqual(len(response.data["intervals"]), 1)

        response = self.client.post(
            reverse("working-hours"),
            {
                "date": self.target_date.isoformat(),
                "intervals": [
                    {"start_time": "12:00", "end_time": "15:00"},
                    {"start_time": "16:00", "end_time": "19:00"},
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["source"], "date")
        self.assertEqual(len(response.data["intervals"]), 2)

        response = self.client.delete(
            reverse(
                "reset-day-schedule",
                kwargs={"selected_date": self.target_date.isoformat()},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["source"], "weekly")
        self.assertFalse(WorkSchedule.objects.exists())

    def test_day_off(self):
        response = self.client.post(
            reverse("days-off"),
            {"date": self.target_date.isoformat()},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["is_day_off"])
        self.assertEqual(response.data["intervals"], [])

    def test_weekly_day_off(self):
        response = self._weekly([])
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["is_day_off"])

    def test_overlap_rejected(self):
        response = self._weekly([
            {"start_time": "10:00", "end_time": "14:00"},
            {"start_time": "13:00", "end_time": "17:00"},
        ])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    def test_client_cannot_change_schedule(self):
        self.client.force_authenticate(user=self.client_user)
        response = self._weekly([])
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_day_off_conflicts_with_confirmed_booking(self):
        Booking.objects.create(
            master=self.master,
            client=self.client_user,
            service=self.service,
            date=self.target_date,
            start_time=time(11, 0),
            end_time=time(12, 0),
            status=Booking.Status.CONFIRMED,
        )
        response = self.client.post(
            reverse("days-off"),
            {"date": self.target_date.isoformat()},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(WorkSchedule.objects.exists())

    def test_weekly_change_conflicts_with_confirmed_booking(self):
        Booking.objects.create(
            master=self.master,
            client=self.client_user,
            service=self.service,
            date=self.target_date,
            start_time=time(11, 0),
            end_time=time(12, 0),
            status=Booking.Status.CONFIRMED,
        )
        response = self._weekly([
            {"start_time": "14:00", "end_time": "18:00"}
        ])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(WeeklySchedule.objects.exists())

    def test_past_date_rejected(self):
        past = (timezone.localdate() - timedelta(days=1)).isoformat()
        response = self.client.post(
            reverse("days-off"), {"date": past}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
