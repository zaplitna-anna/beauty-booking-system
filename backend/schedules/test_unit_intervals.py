from datetime import date, time
from types import SimpleNamespace

from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from schedules.services import _as_dict, _check_booking_conflicts, _contains


class ScheduleIntervalUnitTests(SimpleTestCase):
    def setUp(self):
        self.booking = SimpleNamespace(
            date=date(2026, 12, 7),
            start_time=time(11, 0),
            end_time=time(12, 0),
        )
        self.hours = [{"start_time": time(10, 0), "end_time": time(18, 0)}]

    def test_intervals_are_serialized_to_hh_mm(self):
        intervals = [
            SimpleNamespace(start_time=time(9, 30), end_time=time(17, 0))
        ]
        self.assertEqual(
            _as_dict(intervals),
            [{"start_time": "09:30", "end_time": "17:00"}],
        )

    def test_booking_fits_inside_working_hours(self):
        self.assertTrue(_contains(self.booking, self.hours))

    def test_booking_before_working_hours_is_rejected(self):
        morning = SimpleNamespace(start_time=time(9, 30), end_time=time(11, 0))
        self.assertFalse(_contains(morning, self.hours))

    def test_booking_after_working_hours_is_rejected(self):
        evening = SimpleNamespace(start_time=time(17, 30), end_time=time(18, 30))
        self.assertFalse(_contains(evening, self.hours))

    def test_schedule_change_preserving_booking_is_allowed(self):
        self.assertIsNone(_check_booking_conflicts([self.booking], self.hours))

    def test_schedule_change_conflicting_with_booking_is_rejected(self):
        new_hours = [{"start_time": time(13, 0), "end_time": time(18, 0)}]
        with self.assertRaises(ValidationError):
            _check_booking_conflicts([self.booking], new_hours)