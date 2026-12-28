from allauth.account.adapter import get_adapter
from allauth.account.utils import setup_user_email
from dj_rest_auth.registration.serializers import RegisterSerializer
from dj_rest_auth.serializers import LoginSerializer, PasswordResetSerializer
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django_countries.serializer_fields import CountryField
from phonenumber_field.serializerfields import PhoneNumberField
from rest_framework import serializers

from .emails import send_account_email

User = get_user_model()


class CustomPasswordResetSerializer(PasswordResetSerializer):
    def save(self):
        email = self.validated_data["email"]
        active_users = User.objects.filter(email__iexact=email, is_active=True)

        for user in active_users:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            send_account_email(
                to=user.email,
                subject="Reset your Chapbook password",
                message="Use the button below to choose a new password. "
                "The link works for 1 hour.",
                button="Reset password",
                url=f"{settings.FRONTEND_URL}/reset-password/{uid}/{token}",
                footer="If you didn't request this, you can ignore this email.",
            )


class CustomLoginSerializer(LoginSerializer):
    @staticmethod
    def validate_email_verification_status(user):
        try:
            LoginSerializer.validate_email_verification_status(user)
        except serializers.ValidationError:
            # The code lets the website offer to send the email again.
            raise serializers.ValidationError(
                {
                    "code": "email_not_confirmed",
                    "detail": "Confirm your email address before you log in.",
                }
            )


class UserSerializer(serializers.ModelSerializer):
    gender = serializers.CharField(source="profile.gender")
    phone_number = PhoneNumberField(source="profile.phone_number")
    profile_photo = serializers.SerializerMethodField()
    country = CountryField(source="profile.country")
    city = serializers.CharField(source="profile.city")

    class Meta:
        model = User
        fields = [
            "pk",
            "id",
            "email",
            "first_name",
            "last_name",
            "gender",
            "phone_number",
            "profile_photo",
            "country",
            "city",
        ]
        # A new address would need confirming, so it can't be changed here.
        read_only_fields = ["email"]

    def get_profile_photo(self, obj):
        photo = getattr(getattr(obj, "profile", None), "profile_photo", None)
        return photo.url if photo else None

    def to_representation(self, instance):
        representation = super(UserSerializer, self).to_representation(instance)
        if instance.is_superuser:
            representation["admin"] = True
        return representation


class CustomRegisterSerializer(RegisterSerializer):
    username = None
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    password1 = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)

    def get_cleaned_data(self):
        super().get_cleaned_data()
        return {
            "email": self.validated_data.get("email", ""),
            "first_name": self.validated_data.get("first_name", ""),
            "last_name": self.validated_data.get("last_name", ""),
            "password1": self.validated_data.get("password1", ""),
        }

    def save(self, request):
        adapter = get_adapter()
        user = adapter.new_user(request)
        self.cleaned_data = self.get_cleaned_data()
        user = adapter.save_user(request, user, self)
        user.save()

        setup_user_email(request, user, [])
        return user
