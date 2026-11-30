from django.utils import timezone
from rest_framework import serializers

from .models import WorkInterval, WorkSchedule


class WorkIntervalSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkInterval
        fields = ["id", "start_time", "end_time"]
        read_only_fields = fields


class WorkScheduleSerializer(serializers.ModelSerializer):
    intervals = WorkIntervalSerializer(many=True, read_only=True)

    class Meta:
        model = WorkSchedule
        fields = ["id", "master", "date", "is_day_off", "intervals"]
        read_only_fields = fields


class IntervalInputSerializer(serializers.Serializer):
    start_time = serializers.TimeField(format="%H:%M")
    end_time = serializers.TimeField(format="%H:%M")

    def validate(self, attrs):
        if attrs["start_time"] >= attrs["end_time"]:
            raise serializers.ValidationError(
                "Кінець інтервалу має бути пізніше початку."
            )
        return attrs


def check_intervals(intervals):
    """Інтервали можуть торкатися, але не перекриватися."""
    ordered = sorted(intervals, key=lambda item: item["start_time"])
    for index in range(1, len(ordered)):
        if ordered[index]["start_time"] < ordered[index - 1]["end_time"]:
            raise serializers.ValidationError(
                "Робочі інтервали не повинні перекриватися."
            )
    return ordered


class WeeklyHoursInputSerializer(serializers.Serializer):
    intervals = IntervalInputSerializer(many=True, allow_empty=True)

    def validate_intervals(self, value):
        return check_intervals(value)


class DateInputMixin:
    def validate_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError(
                "Не можна змінювати графік за минулі дати."
            )
        return value


class DailyHoursInputSerializer(DateInputMixin, serializers.Serializer):
    date = serializers.DateField()
    intervals = IntervalInputSerializer(many=True, allow_empty=False)

    def validate_intervals(self, value):
        return check_intervals(value)


class DayOffInputSerializer(DateInputMixin, serializers.Serializer):
    date = serializers.DateField()


class DateQuerySerializer(serializers.Serializer):
    date = serializers.DateField()
