from django_countries.serializer_fields import CountryField
from rest_framework import serializers

from .models import Profile


class PublicProfileSerializer(serializers.ModelSerializer):
    """What anyone can see. Contact details belong in ProfileSerializer."""

    first_name = serializers.CharField(source="user.first_name")
    last_name = serializers.CharField(source="user.last_name")
    full_name = serializers.SerializerMethodField()
    profile_photo = serializers.SerializerMethodField()
    country = CountryField(name_only=True)

    class Meta:
        model = Profile
        fields = [
            "id",
            "first_name",
            "last_name",
            "full_name",
            "profile_photo",
            "country",
            "city",
            "twitter_handle",
            "about_me",
        ]

    def get_full_name(self, obj):
        return f"{obj.user.first_name.title()} {obj.user.last_name.title()}"

    def get_profile_photo(self, obj):
        try:
            return obj.profile_photo.url if obj.profile_photo else None
        except Exception:
            return None


class ProfileSerializer(PublicProfileSerializer):
    """A person's own profile, including their private details."""

    email = serializers.EmailField(source="user.email")

    class Meta(PublicProfileSerializer.Meta):
        fields = PublicProfileSerializer.Meta.fields + [
            "email",
            "phone_number",
            "gender",
        ]


class UpdateProfileSerializer(serializers.ModelSerializer):
    country = CountryField(name_only=True, allow_blank=True)

    class Meta:
        model = Profile
        fields = [
            "phone_number",
            "profile_photo",
            "about_me",
            "gender",
            "country",
            "city",
            "twitter_handle",
        ]


class FollowingSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(source="user.first_name")
    last_name = serializers.CharField(source="user.last_name")

    class Meta:
        model = Profile
        fields = [
            "first_name",
            "last_name",
            "profile_photo",
            "about_me",
            "twitter_handle",
        ]
