from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import IsMaster
from .profile_serializers import (
    MasterProfileUpdateSerializer,
    MasterPublicProfileSerializer,
)


class MasterProfileView(APIView):
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        return [IsMaster()]

    def get(self, request):
        master = User.objects.filter(
            role=User.Role.MASTER,
            is_active=True,
        ).first()

        if master is None:
            return Response(
                {"message": "Профіль майстра поки не налаштований."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = MasterPublicProfileSerializer(
            master,
            context={"request": request},
        )
        return Response(serializer.data)

    def patch(self, request):
        master = request.user
        serializer = MasterProfileUpdateSerializer(
            master,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        old_photo_name = master.photo.name if master.photo else None
        old_photo_storage = master.photo.storage if master.photo else None

        serializer.save()

        new_photo_name = master.photo.name if master.photo else None
        if old_photo_name and old_photo_name != new_photo_name:
            old_photo_storage.delete(old_photo_name)

        return Response(
            MasterPublicProfileSerializer(
                master,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )
