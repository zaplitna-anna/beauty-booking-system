from datetime import timedelta
import os

from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import ValidationError


def booking_window():
    days = int(getattr(
        settings, "BOOKING_WINDOW_DAYS", os.getenv("BOOKING_WINDOW_DAYS", "28")
    ))
    if days < 1:
        raise ValueError("BOOKING_WINDOW_DAYS має бути додатним числом.")
    today = timezone.localdate()
    return {
        "min_date": today,
        "max_date": today + timedelta(days=days),
        "booking_window_days": days,
    }


def validate_booking_date(date):
    bounds = booking_window()
    if date < bounds["min_date"]:
        raise ValidationError({"date": "Не можна записатися на минулу дату."})
    if date > bounds["max_date"]:
        raise ValidationError({
            "date": (
                f"Запис доступний не більше ніж на "
                f"{bounds['booking_window_days']} днів наперед "
                f"(до {bounds['max_date'].strftime('%d.%m.%Y')} включно)."
            )
        })
    return bounds
