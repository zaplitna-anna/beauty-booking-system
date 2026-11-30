from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from users.permissions import IsMaster

from .models import Service
from .serializers import (
    ServiceSerializer,
    ServiceUpdateSerializer,
)


class ServicesStatusView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "message": "Модуль послуг працює."
        })


class ServiceListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        services = Service.objects.filter(is_active=True)

        serializer = ServiceSerializer(
            services,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class MasterServiceListView(APIView):
    permission_classes = [IsMaster]

    def get(self, request):
        # Майстер бачить усі власні послуги.
        services = Service.objects.filter(
            master=request.user
        )

        serializer = ServiceSerializer(
            services,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class ServiceCreateView(APIView):
    permission_classes = [IsMaster]

    def post(self, request):
        serializer = ServiceSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(master=request.user)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )


class ServiceUpdateView(APIView):
    permission_classes = [IsMaster]

    def patch(self, request, service_id):
        service = get_object_or_404(
            Service,
            id=service_id,
            master=request.user
        )

        allowed_fields = {
            "name",
            "description",
            "price",
            "duration_minutes",
        }

        unexpected_fields = (
            set(request.data.keys()) - allowed_fields
        )

        if unexpected_fields:
            return Response(
                {
                    "message": "Запит містить недозволені поля.",
                    "fields": sorted(unexpected_fields),
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ServiceUpdateSerializer(
            service,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            ServiceSerializer(service).data,
            status=status.HTTP_200_OK
        )


class ServiceDeactivateView(APIView):
    permission_classes = [IsMaster]

    def post(self, request, service_id):
        service = get_object_or_404(
            Service,
            id=service_id,
            master=request.user
        )

        service.deactivate()

        return Response(
            {
                "message": "Послугу деактивовано.",
                "service": ServiceSerializer(service).data
            },
            status=status.HTTP_200_OK
        )


class ServiceActivateView(APIView):
    permission_classes = [IsMaster]

    def post(self, request, service_id):
        service = get_object_or_404(
            Service,
            id=service_id,
            master=request.user
        )

        service.is_active = True
        service.save(update_fields=["is_active"])

        return Response(
            {
                "message": "Послугу активовано.",
                "service": ServiceSerializer(service).data
            },
            status=status.HTTP_200_OK
        )
