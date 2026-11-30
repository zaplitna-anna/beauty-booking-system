from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from bookings.models import Booking
from users.models import User

from .models import (
    WeeklySchedule,
    WeeklyWorkInterval,
    WorkInterval,
    WorkSchedule,
)

DAY_NAMES = [
    "Понеділок", "Вівторок", "Середа", "Четвер",
    "П'ятниця", "Субота", "Неділя",
]


def _as_dict(intervals):
    return [
        {
            "start_time": entry.start_time.strftime("%H:%M"),
            "end_time": entry.end_time.strftime("%H:%M"),
        }
        for entry in intervals
    ]


def _weekly_intervals(master, weekday):
    schedule = (
        WeeklySchedule.objects.filter(master=master, weekday=weekday)
        .prefetch_related("intervals")
        .first()
    )
    if schedule is None:
        return None
    return list(schedule.intervals.all())


def get_effective_schedule(master, date):
    override = (
        WorkSchedule.objects.filter(master=master, date=date)
        .prefetch_related("intervals")
        .first()
    )

    if override is not None:
        intervals = [] if override.is_day_off else list(override.intervals.all())
        source = "date"
    else:
        weekly = _weekly_intervals(master, date.weekday())
        intervals = [] if weekly is None else weekly
        source = "unset" if weekly is None else "weekly"

    return {
        "date": date.isoformat(),
        "weekday": date.weekday(),
        "weekday_name": DAY_NAMES[date.weekday()],
        "source": source,
        "is_day_off": not bool(intervals),
        "intervals": _as_dict(intervals),
    }


def get_weekly_schedule(master):
    days = {
        day.weekday: day
        for day in WeeklySchedule.objects.filter(master=master)
        .prefetch_related("intervals")
    }

    result = []
    for weekday, name in enumerate(DAY_NAMES):
        schedule = days.get(weekday)
        intervals = list(schedule.intervals.all()) if schedule else []
        result.append({
            "weekday": weekday,
            "weekday_name": name,
            "is_day_off": not bool(intervals),
            "is_configured": schedule is not None,
            "intervals": _as_dict(intervals),
        })
    return result


def _contains(booking, intervals):
    return any(
        interval["start_time"] <= booking.start_time
        and booking.end_time <= interval["end_time"]
        for interval in intervals
    )


def _check_booking_conflicts(bookings, intervals):
    for booking in bookings:
        if not _contains(booking, intervals):
            raise ValidationError({
                "intervals": (
                    f"Неможливо змінити графік: на {booking.date} "
                    f"є підтверджений запис {booking.start_time.strftime('%H:%M')}–"
                    f"{booking.end_time.strftime('%H:%M')}."
                )
            })


def _confirmed_bookings(master, date):
    return Booking.objects.filter(
        master=master,
        date=date,
        status=Booking.Status.CONFIRMED,
    )


@transaction.atomic
def save_date_override(master, date, intervals, *, is_day_off=False):
    User.objects.select_for_update().get(pk=master.pk)
    desired = [] if is_day_off else intervals
    _check_booking_conflicts(_confirmed_bookings(master, date), desired)

    schedule, _ = WorkSchedule.objects.update_or_create(
        master=master,
        date=date,
        defaults={"is_day_off": is_day_off},
    )
    schedule.intervals.all().delete()
    if desired:
        WorkInterval.objects.bulk_create([
            WorkInterval(schedule=schedule, **entry) for entry in desired
        ])

    return get_effective_schedule(master, date)


@transaction.atomic
def save_weekly_day(master, weekday, intervals):
    User.objects.select_for_update().get(pk=master.pk)

    overridden_dates = set(
        WorkSchedule.objects.filter(
            master=master,
            date__gte=timezone.localdate(),
        ).values_list("date", flat=True)
    )
    bookings = Booking.objects.filter(
        master=master,
        date__gte=timezone.localdate(),
        status=Booking.Status.CONFIRMED,
    )
    applicable = (
        booking for booking in bookings
        if booking.date.weekday() == weekday
        and booking.date not in overridden_dates
    )
    _check_booking_conflicts(applicable, intervals)

    schedule, _ = WeeklySchedule.objects.get_or_create(
        master=master, weekday=weekday
    )
    schedule.intervals.all().delete()
    if intervals:
        WeeklyWorkInterval.objects.bulk_create([
            WeeklyWorkInterval(schedule=schedule, **entry)
            for entry in intervals
        ])

    return get_weekly_schedule(master)[weekday]


@transaction.atomic
def remove_date_override(master, date):
    User.objects.select_for_update().get(pk=master.pk)
    intervals = _weekly_intervals(master, date.weekday()) or []
    normalized = [
        {"start_time": item.start_time, "end_time": item.end_time}
        for item in intervals
    ]
    _check_booking_conflicts(_confirmed_bookings(master, date), normalized)
    removed, _ = WorkSchedule.objects.filter(
        master=master, date=date
    ).delete()
    if not removed:
        raise ValidationError({"date": "Для цієї дати немає змін графіка."})
    return get_effective_schedule(master, date)
