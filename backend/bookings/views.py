from datetime import datetime

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from services.models import Service
from users.permissions import IsClient, IsMaster

from .models import Booking
from .policy import booking_window
from .serializers import (
    AvailableSlotsQuerySerializer,
    BookingCreateSerializer,
    BookingSerializer,
    ManualBookingCreateSerializer,
)
from .services import BookingService


class BookingStatusView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"message": "Модуль бронювань працює."})


class BookingWindowView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        bounds = booking_window()
        return Response({
            "min_date": bounds["min_date"].isoformat(),
            "max_date": bounds["max_date"].isoformat(),
            "booking_window_days": bounds["booking_window_days"],
        })


class AvailableSlotsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        serializer = AvailableSlotsQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        service = get_object_or_404(
            Service.objects.select_related("master"),
            pk=serializer.validated_data["service"],
            is_active=True,
        )
        date = serializer.validated_data["date"]
        slots = BookingService.get_available_slots(service, date)
        return Response({
            "service": str(service.id),
            "date": date.isoformat(),
            "slots": slots,
        })


class BookingCreateView(APIView):
    permission_classes = [IsClient]

    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        service = get_object_or_404(Service, pk=values["service"], is_active=True)
        booking = BookingService.create_booking(
            request.user,
            service,
            datetime.combine(values["date"], values["start_time"]),
        )
        return Response(
            BookingSerializer(booking).data,
            status=status.HTTP_201_CREATED,
        )


class ClientBookingsView(APIView):
    permission_classes = [IsClient]

    def get(self, request):
        bookings = Booking.objects.filter(client=request.user).select_related(
            "service", "client"
        )
        return Response(BookingSerializer(bookings, many=True).data)


class BookingCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, booking_id):
        booking = BookingService.cancel_booking(booking_id, request.user)
        return Response(BookingSerializer(booking).data)


class MasterBookingsView(APIView):
    permission_classes = [IsMaster]

    def get(self, request):
        bookings = Booking.objects.filter(master=request.user).select_related(
            "service", "client"
        )
        return Response(BookingSerializer(bookings, many=True).data)


class ManualBookingView(APIView):
    permission_classes = [IsMaster]

    def post(self, request):
        serializer = ManualBookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        service = get_object_or_404(
            Service, pk=values["service"], master=request.user, is_active=True
        )
        booking = BookingService.create_manual_booking(
            request.user,
            service,
            datetime.combine(values["date"], values["start_time"]),
            values["customer_name"],
            values["customer_phone"],
        )
        return Response(
            BookingSerializer(booking).data,
            status=status.HTTP_201_CREATED,
        )
