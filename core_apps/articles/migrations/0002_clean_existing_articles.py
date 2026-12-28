from django.db import migrations

from core_apps.articles.html import clean_article_html


def clean(apps, schema_editor):
    Article = apps.get_model("articles", "Article")
    for article in Article.objects.only("body").iterator():
        body = clean_article_html(article.body)
        if body != article.body:
            Article.objects.filter(pk=article.pk).update(body=body)


class Migration(migrations.Migration):
    dependencies = [("articles", "0001_initial")]

    operations = [migrations.RunPython(clean, migrations.RunPython.noop)]
