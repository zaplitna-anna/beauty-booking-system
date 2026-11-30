from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from schedules.services import get_effective_schedule
from users.models import User

from .models import Booking
from .policy import validate_booking_date


class BookingService:
    SLOT_STEP_MINUTES = 30

    @staticmethod
    def get_available_slots(service, date):
        """Повертає вільні початки запису у форматі HH:MM."""
        validate_booking_date(date)
        if not service.is_active:
            raise ValidationError({"service": "Послуга більше недоступна."})

        effective = get_effective_schedule(service.master, date)
        if effective["is_day_off"]:
            return []

        busy = list(Booking.objects.filter(
            master=service.master,
            date=date,
            status=Booking.Status.CONFIRMED,
        ).values_list("start_time", "end_time"))

        now = timezone.localtime()
        step = timedelta(minutes=BookingService.SLOT_STEP_MINUTES)
        duration = timedelta(minutes=service.duration_minutes)
        slots = []

        for interval in effective["intervals"]:
            interval_start = datetime.combine(
                date, datetime.strptime(interval["start_time"], "%H:%M").time()
            )
            interval_end = datetime.combine(
                date, datetime.strptime(interval["end_time"], "%H:%M").time()
            )
            candidate = interval_start

            while candidate + duration <= interval_end:
                candidate_end = candidate + duration
                start_time = candidate.time()
                end_time = candidate_end.time()

                is_future = (
                    date > now.date()
                    or (
                        date == now.date()
                        and start_time > now.time().replace(tzinfo=None)
                    )
                )
                overlaps = any(
                    start_time < booked_end and end_time > booked_start
                    for booked_start, booked_end in busy
                )
                if is_future and not overlaps:
                    slots.append(start_time.strftime("%H:%M"))

                candidate += step

        return sorted(set(slots))

    @staticmethod
    def is_slot_available(service, start_at):
        start_time = start_at.time()
        if start_time.second or start_time.microsecond:
            return False
        return (
            start_time.strftime("%H:%M")
            in BookingService.get_available_slots(service, start_at.date())
        )

    @staticmethod
    def _create_booking(*, service, start_at, client=None, master=None,
                        customer_name="", customer_phone=""):
        date = start_at.date()
        validate_booking_date(date)
        if not service.is_active:
            raise ValidationError({"service": "Послуга більше недоступна."})
        if master is not None and master.pk != service.master_id:
            raise PermissionDenied("Ця послуга не належить майстру.")

        # Та сама блокування рядка майстра використовується в schedules/services.py.
        # Це захищає від двох одночасних бронювань одного й того ж часу.
        with transaction.atomic():
            User.objects.select_for_update().get(pk=service.master_id)
            # Повторно читаємо послугу під блокуванням: статус міг змінитися.
            service.refresh_from_db()
            if not BookingService.is_slot_available(service, start_at):
                raise ValidationError({"start_time": "Обраний час уже недоступний."})

            end_at = start_at + timedelta(minutes=service.duration_minutes)
            booking = Booking(
                client=client,
                master=service.master,
                service=service,
                date=date,
                start_time=start_at.time(),
                end_time=end_at.time(),
                customer_name=customer_name,
                customer_phone=customer_phone,
                status=Booking.Status.CONFIRMED,
            )
            booking.full_clean()
            booking.save()
            return booking

    @staticmethod
    def create_booking(client, service, start_at):
        return BookingService._create_booking(
            service=service, start_at=start_at, client=client
        )

    @staticmethod
    def create_manual_booking(master, service, start_at, customer_name, customer_phone):
        return BookingService._create_booking(
            service=service,
            start_at=start_at,
            master=master,
            customer_name=customer_name,
            customer_phone=customer_phone,
        )

    @staticmethod
    def cancel_booking(booking_id, actor):
        with transaction.atomic():
            # Блокуємо спочатку майстра для спільного порядку блокувань із create.
            booking_info = Booking.objects.filter(pk=booking_id).values(
                "master_id", "client_id"
            ).first()
            if booking_info is None:
                from rest_framework.exceptions import NotFound
                raise NotFound("Бронювання не знайдено.")

            is_client_owner = booking_info["client_id"] == actor.pk
            is_master_owner = booking_info["master_id"] == actor.pk
            if not (is_client_owner or is_master_owner):
                from rest_framework.exceptions import NotFound
                raise NotFound("Бронювання не знайдено.")

            User.objects.select_for_update().get(pk=booking_info["master_id"])
            booking = Booking.objects.select_for_update().get(pk=booking_id)
            if booking.status == Booking.Status.CANCELLED:
                return booking

            booking_datetime = timezone.make_aware(
                datetime.combine(booking.date, booking.start_time),
                timezone.get_current_timezone(),
            )
            if booking_datetime <= timezone.now():
                raise ValidationError({
                    "date": "Не можна скасувати запис, який уже почався."
                })

            booking.cancel()
            return booking
