from datetime import date

from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from users.permissions import IsMaster

from .serializers import (
    DailyHoursInputSerializer,
    DateQuerySerializer,
    DayOffInputSerializer,
    WeeklyHoursInputSerializer,
)
from .services import (
    get_effective_schedule,
    get_weekly_schedule,
    remove_date_override,
    save_date_override,
    save_weekly_day,
)


class ScheduleStatusView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"message": "Модуль управління графіком працює."})


class MasterScheduleView(APIView):
    permission_classes = [IsMaster]

    def get(self, request):
        raw_date = request.query_params.get("date", timezone.localdate().isoformat())
        serializer = DateQuerySerializer(data={"date": raw_date})
        serializer.is_valid(raise_exception=True)
        result = get_effective_schedule(
            request.user, serializer.validated_data["date"]
        )
        return Response(result)


class WeeklyScheduleView(APIView):
    permission_classes = [IsMaster]

    def get(self, request):
        return Response(get_weekly_schedule(request.user))


class WeeklyScheduleDayView(APIView):
    permission_classes = [IsMaster]

    def put(self, request, weekday):
        if not 0 <= weekday <= 6:
            return Response(
                {"weekday": "День тижня має бути від 0 до 6."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = WeeklyHoursInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = save_weekly_day(
            request.user, weekday, serializer.validated_data["intervals"]
        )
        return Response(result)


class WorkingHoursView(APIView):
    permission_classes = [IsMaster]

    def post(self, request):
        serializer = DailyHoursInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = save_date_override(
            request.user,
            serializer.validated_data["date"],
            serializer.validated_data["intervals"],
        )
        return Response(result, status=status.HTTP_200_OK)


class DayOffView(APIView):
    permission_classes = [IsMaster]

    def post(self, request):
        serializer = DayOffInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = save_date_override(
            request.user,
            serializer.validated_data["date"],
            [],
            is_day_off=True,
        )
        return Response(result, status=status.HTTP_200_OK)


class ResetDayView(APIView):
    permission_classes = [IsMaster]

    def delete(self, request, selected_date):
        try:
            target = date.fromisoformat(selected_date)
        except ValueError:
            return Response(
                {"date": "Дата має бути у форматі РРРР-ММ-ДД."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if target < timezone.localdate():
            return Response(
                {"date": "Не можна змінювати графік за минулі дати."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(remove_date_override(request.user, target))
