from datetime import time, timedelta

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from schedules.models import (
    WeeklySchedule,
    WeeklyWorkInterval,
    WorkSchedule,
)
from services.models import Service
from users.models import User

from .models import Booking


@override_settings(BOOKING_WINDOW_DAYS=28)
class BookingAPITests(APITestCase):
    def setUp(self):
        self.master = User.objects.create_user(
            email="master-booking@example.com",
            password="TestPassword123!",
            name="Вікторія", last_name="Майстер",
            phone="+380501234567", role=User.Role.MASTER,
        )
        self.client_user = User.objects.create_user(
            email="client-booking@example.com",
            password="TestPassword123!",
            name="Олена", last_name="Клієнт",
            phone="+380671234567", role=User.Role.CLIENT,
        )
        self.other_client = User.objects.create_user(
            email="other-client@example.com",
            password="TestPassword123!",
            name="Марія", last_name="Клієнт",
            phone="+380931234567", role=User.Role.CLIENT,
        )
        self.service = Service.objects.create(
            master=self.master, name="Манікюр",
            description="Догляд за нігтями",
            price="500.00", duration_minutes=60, is_active=True,
        )
        self.date = timezone.localdate() + timedelta(days=7)
        self._set_weekday(self.date, time(10, 0), time(18, 0))

    def _set_weekday(self, date, start, end):
        weekly, _ = WeeklySchedule.objects.get_or_create(
            master=self.master, weekday=date.weekday()
        )
        weekly.intervals.all().delete()
        WeeklyWorkInterval.objects.create(
            schedule=weekly, start_time=start, end_time=end
        )

    def _payload(self, date=None, start="10:00"):
        return {
            "service": str(self.service.pk),
            "date": (date or self.date).isoformat(),
            "start_time": start,
        }

    def _book(self, client=None, date=None, start="10:00"):
        self.client.force_authenticate(user=client or self.client_user)
        return self.client.post(
            reverse("booking-create"), self._payload(date, start), format="json"
        )

    def test_window_is_public_and_28_days(self):
        response = self.client.get(reverse("booking-window"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["booking_window_days"], 28)
        self.assertEqual(
            response.data["max_date"],
            (timezone.localdate() + timedelta(days=28)).isoformat(),
        )

    @override_settings(BOOKING_WINDOW_DAYS=30)
    def test_window_can_be_configured(self):
        response = self.client.get(reverse("booking-window"))
        self.assertEqual(response.data["booking_window_days"], 30)
        beyond = timezone.localdate() + timedelta(days=31)
        response = self.client.get(reverse("available-slots"), {
            "service": str(self.service.pk), "date": beyond.isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_available_slots_returns_real_hours(self):
        response = self.client.get(reverse("available-slots"), {
            "service": str(self.service.pk), "date": self.date.isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("10:00", response.data["slots"])
        self.assertIn("17:00", response.data["slots"])
        self.assertNotIn("17:30", response.data["slots"])

    def test_book_exact_limit_is_allowed(self):
        last_day = timezone.localdate() + timedelta(days=28)
        self._set_weekday(last_day, time(10, 0), time(18, 0))
        response = self._book(date=last_day)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    def test_book_29_days_ahead_is_rejected(self):
        too_late = timezone.localdate() + timedelta(days=29)
        response = self._book(date=too_late)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("date", response.data)
        self.assertFalse(Booking.objects.exists())

    def test_public_slots_29_days_ahead_are_rejected(self):
        response = self.client.get(reverse("available-slots"), {
            "service": str(self.service.pk),
            "date": (timezone.localdate() + timedelta(days=29)).isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_past_date_is_rejected(self):
        past = timezone.localdate() - timedelta(days=1)
        response = self._book(date=past)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_client_creates_booking_with_computed_end_time(self):
        response = self._book()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["start_time"], "10:00:00")
        self.assertEqual(response.data["end_time"], "11:00:00")
        self.assertEqual(response.data["status"], "CONFIRMED")
        self.assertEqual(Booking.objects.first().client, self.client_user)

    def test_second_booking_cannot_overlap(self):
        first = self._book()
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        second = self._book(client=self.other_client, start="10:30")
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Booking.objects.count(), 1)

    def test_cancel_releases_slot(self):
        response = self._book()
        booking_id = response.data["id"]
        response = self.client.post(
            reverse("booking-cancel", kwargs={"booking_id": booking_id})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "CANCELLED")
        again = self._book(start="10:00")
        self.assertEqual(again.status_code, status.HTTP_201_CREATED)

    def test_other_client_cannot_cancel(self):
        response = self._book()
        self.client.force_authenticate(user=self.other_client)
        response = self.client.post(reverse(
            "booking-cancel", kwargs={"booking_id": response.data["id"]}
        ))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_manual_booking_by_master(self):
        self.client.force_authenticate(user=self.master)
        response = self.client.post(reverse("manual-booking"), {
            **self._payload(start="11:00"),
            "customer_name": "Тетяна",
            "customer_phone": "+380991234567",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(Booking.objects.first().client)
        self.assertEqual(response.data["client_name"], "Тетяна")

    def test_manual_booking_is_limited_to_28_days(self):
        self.client.force_authenticate(user=self.master)
        response = self.client.post(reverse("manual-booking"), {
            **self._payload(date=timezone.localdate() + timedelta(days=180)),
            "customer_name": "Тетяна",
            "customer_phone": "+380991234567",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_client_cannot_create_manual_booking(self):
        self.client.force_authenticate(user=self.client_user)
        response = self.client.post(reverse("manual-booking"), {
            **self._payload(),
            "customer_name": "Тетяна",
            "customer_phone": "+380991234567",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    def test_without_login_cannot_create_booking(self):
        response = self.client.post(
            reverse("booking-create"), self._payload(), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_client_sees_only_own_bookings(self):
        self.assertEqual(self._book().status_code, status.HTTP_201_CREATED)
        self.client.force_authenticate(user=self.other_client)
        response = self.client.get(reverse("my-bookings"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_master_sees_bookings(self):
        self.assertEqual(self._book().status_code, status.HTTP_201_CREATED)
        self.client.force_authenticate(user=self.master)
        response = self.client.get(reverse("master-bookings"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_date_override_as_day_off_disables_slots(self):
        WorkSchedule.objects.create(
            master=self.master, date=self.date, is_day_off=True
        )
        response = self.client.get(reverse("available-slots"), {
            "service": str(self.service.pk), "date": self.date.isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["slots"], [])
        self.assertEqual(self._book().status_code, status.HTTP_400_BAD_REQUEST)

    def test_off_grid_seconds_rejected(self):
        response = self._book(start="10:00:30")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_service_cannot_be_booked(self):
        self.service.is_active = False
        self.service.save(update_fields=["is_active"])
        response = self._book()
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
