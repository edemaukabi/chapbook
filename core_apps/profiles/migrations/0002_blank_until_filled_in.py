import django_countries.fields
import phonenumber_field.modelfields
from django.conf import settings
from django.db import migrations, models

PLACEHOLDER_BIO = "say something about yourself"
PLACEHOLDER_PHONE = "+2348031234567"
PLACEHOLDER_PHOTO = "/profile_default.png"


def clear_placeholders(apps, schema_editor):
    Profile = apps.get_model("profiles", "Profile")
    User = apps.get_model("users", "User")
    # "Lagos, Nigeria" may be true for someone who filled in their profile, so it only
    # goes from profiles nobody has touched.
    Profile.objects.filter(
        about_me=PLACEHOLDER_BIO,
        profile_photo=PLACEHOLDER_PHOTO,
        phone_number=PLACEHOLDER_PHONE,
        city="Lagos",
        country="NG",
    ).update(city="", country="")
    Profile.objects.filter(about_me=PLACEHOLDER_BIO).update(about_me="")
    Profile.objects.filter(phone_number=PLACEHOLDER_PHONE).update(phone_number="")
    Profile.objects.filter(profile_photo=PLACEHOLDER_PHOTO).update(profile_photo="")
    for user in User.objects.filter(profile__isnull=True):
        Profile.objects.create(user=user)


class Migration(migrations.Migration):
    dependencies = [
        ("profiles", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            "profile", "phone_number",
            phonenumber_field.modelfields.PhoneNumberField(
                blank=True, max_length=30, region=None, verbose_name="phone number"
            ),
        ),
        migrations.AlterField(
            "profile", "about_me", models.TextField(blank=True, verbose_name="about me")
        ),
        migrations.AlterField(
            "profile", "country",
            django_countries.fields.CountryField(
                blank=True, max_length=2, verbose_name="country"
            ),
        ),
        migrations.AlterField(
            "profile", "city",
            models.CharField(blank=True, max_length=180, verbose_name="city"),
        ),
        migrations.AlterField(
            "profile", "profile_photo",
            models.ImageField(blank=True, upload_to="", verbose_name="profile photo"),
        ),
        migrations.RunPython(clear_placeholders, migrations.RunPython.noop),
    ]
