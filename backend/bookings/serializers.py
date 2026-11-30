from rest_framework import serializers

from users.models import ua_phone_validator

from .models import Booking
from .policy import validate_booking_date


class BookingSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(
        source="get_status_display", read_only=True
    )
    service_name = serializers.CharField(source="service.name", read_only=True)
    client_name = serializers.SerializerMethodField()
    client_phone = serializers.SerializerMethodField()

    def get_client_name(self, obj):
        if obj.client_id:
            return f"{obj.client.name} {obj.client.last_name}".strip()
        return obj.customer_name

    def get_client_phone(self, obj):
        return obj.client.phone if obj.client_id else obj.customer_phone

    class Meta:
        model = Booking
        fields = [
            "id", "client", "master", "service", "service_name",
            "date", "start_time", "end_time", "status", "status_label",
            "customer_name", "customer_phone", "client_name", "client_phone",
        ]
        read_only_fields = fields


class AvailableSlotsQuerySerializer(serializers.Serializer):
    service = serializers.UUIDField()
    date = serializers.DateField()

    def validate_date(self, value):
        validate_booking_date(value)
        return value


class BookingCreateSerializer(serializers.Serializer):
    service = serializers.UUIDField()
    date = serializers.DateField()
    start_time = serializers.TimeField(input_formats=["%H:%M", "%H:%M:%S"])

    def validate_date(self, value):
        validate_booking_date(value)
        return value


class ManualBookingCreateSerializer(BookingCreateSerializer):
    customer_name = serializers.CharField(max_length=150, trim_whitespace=True)
    customer_phone = serializers.CharField(
        max_length=13, validators=[ua_phone_validator]
    )
