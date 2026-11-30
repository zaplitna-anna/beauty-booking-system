from rest_framework import serializers

from .models import User


class MasterPublicProfileSerializer(serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "name",
            "last_name",
            "specialization",
            "about",
            "experience_years",
            "photo_url",
        ]

    def get_photo_url(self, obj):
        if not obj.photo:
            return None

        request = self.context.get("request")
        url = obj.photo.url
        return request.build_absolute_uri(url) if request else url


class MasterProfileUpdateSerializer(serializers.ModelSerializer):
    photo = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = User
        fields = [
            "name",
            "last_name",
            "specialization",
            "about",
            "experience_years",
            "photo",
        ]

    def validate_photo(self, value):
        if value is None:
            return value

        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Розмір фотографії не повинен перевищувати 5 МБ."
            )

        image_format = getattr(getattr(value, "image", None), "format", None)
        if image_format not in {"JPEG", "PNG", "WEBP"}:
            raise serializers.ValidationError(
                "Дозволені лише зображення JPEG, PNG або WebP."
            )

        return value
