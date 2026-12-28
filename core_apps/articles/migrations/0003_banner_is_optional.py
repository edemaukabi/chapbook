from django.db import migrations, models


def clear_missing_banner(apps, schema_editor):
    apps.get_model("articles", "Article").objects.filter(
        banner_image="/profile_default.png"
    ).update(banner_image="")


class Migration(migrations.Migration):
    dependencies = [("articles", "0002_clean_existing_articles")]

    operations = [
        migrations.AlterField(
            "article", "banner_image",
            models.ImageField(blank=True, upload_to="", verbose_name="banner image"),
        ),
        migrations.RunPython(clear_missing_banner, migrations.RunPython.noop),
    ]
