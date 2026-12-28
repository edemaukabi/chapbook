from django.db import migrations


def confirm(apps, schema_editor):
    """People who joined before confirmation was required keep their access."""
    User = apps.get_model("users", "User")
    EmailAddress = apps.get_model("account", "EmailAddress")
    for user in User.objects.all():
        address = EmailAddress.objects.filter(email__iexact=user.email).first()
        if address is None:
            address = EmailAddress(user=user)
        elif address.user_id != user.pk:
            continue
        address.email = user.email
        address.verified = True
        address.primary = True
        EmailAddress.objects.filter(user=user, primary=True).exclude(
            pk=address.pk
        ).update(primary=False)
        address.save()


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0001_initial"),
        ("account", "0002_email_max_length"),
    ]

    operations = [migrations.RunPython(confirm, migrations.RunPython.noop)]
