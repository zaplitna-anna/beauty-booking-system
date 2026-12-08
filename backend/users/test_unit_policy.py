from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from bookings.policy import booking_window, validate_booking_date
from bookings.services import BookingService


class BookingWindowUnitTests(SimpleTestCase):
    @override_settings(BOOKING_WINDOW_DAYS=28)
    def test_window_defaults_to_28_days(self):
        today = timezone.localdate()
        result = booking_window()

        self.assertEqual(result["min_date"], today)
        self.assertEqual(result["max_date"], today + timedelta(days=28))
        self.assertEqual(result["booking_window_days"], 28)

    @override_settings(BOOKING_WINDOW_DAYS=7)
    def test_window_supports_custom_period(self):
        result = booking_window()
        self.assertEqual(result["booking_window_days"], 7)
        self.assertEqual(
            result["max_date"], timezone.localdate() + timedelta(days=7)
        )

    @override_settings(BOOKING_WINDOW_DAYS=0)
    def test_zero_window_is_invalid(self):
        with self.assertRaises(ValueError):
            booking_window()

    @override_settings(BOOKING_WINDOW_DAYS=28)
    def test_today_is_allowed(self):
        bounds = validate_booking_date(timezone.localdate())
        self.assertEqual(bounds["booking_window_days"], 28)

    @override_settings(BOOKING_WINDOW_DAYS=28)
    def test_last_day_is_allowed(self):
        last_day = timezone.localdate() + timedelta(days=28)
        self.assertEqual(validate_booking_date(last_day)["max_date"], last_day)

    @override_settings(BOOKING_WINDOW_DAYS=28)
    def test_past_date_is_rejected(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        with self.assertRaises(ValidationError):
            validate_booking_date(yesterday)

    @override_settings(BOOKING_WINDOW_DAYS=28)
    def test_date_after_window_is_rejected(self):
        day_29 = timezone.localdate() + timedelta(days=29)
        with self.assertRaises(ValidationError):
            validate_booking_date(day_29)


class SlotValidationUnitTests(SimpleTestCase):
    def setUp(self):
        self.start_at = datetime.combine(
            timezone.localdate() + timedelta(days=1), time(10, 0)
        )

    def test_slot_on_the_list_is_available(self):
        with patch.object(
            BookingService, "get_available_slots", return_value=["10:00", "10:30"]
        ) as get_slots:
            self.assertTrue(BookingService.is_slot_available(None, self.start_at))
            get_slots.assert_called_once()

    def test_slot_missing_from_list_is_unavailable(self):
        with patch.object(
            BookingService, "get_available_slots", return_value=["11:00"]
        ):
            self.assertFalse(BookingService.is_slot_available(None, self.start_at))

    def test_slot_with_seconds_is_rejected_without_database_query(self):
        with patch.object(BookingService, "get_available_slots") as get_slots:
            start_at = self.start_at.replace(second=15)
            self.assertFalse(BookingService.is_slot_available(None, start_at))
            get_slots.assert_not_called()