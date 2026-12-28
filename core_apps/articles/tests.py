import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.mail import EmailMessage
from rest_framework.test import APIClient

from .models import Article

User = get_user_model()


@pytest.fixture
def articles(db):
    ada = User.objects.create_user(
        first_name="Ada", last_name="Obi", email="ada@example.com", password="x"
    )
    ben = User.objects.create_user(
        first_name="Ben", last_name="Musa", email="ben@example.com", password="x"
    )

    def make(author, title, body, *tags):
        article = Article.objects.create(
            author=author, title=title, description="About it", body=body
        )
        article.tags.add(*tags)

    make(ada, "Django for beginners", "<p>Models and views.</p>", "python", "web")
    # Newer than the article above, so only ranking can put that one first.
    make(ben, "Notes from a kitchen", "<p>I was baking after a talk on Django.</p>", "food")
    make(ada, "Growing tomatoes", "<p>Water them daily.</p>", "garden")


def search(text, **extra):
    response = APIClient().get("/api/v1/articles/", {"search": text, **extra})
    assert response.status_code == 200
    return [row["title"] for row in response.data["results"]]


@pytest.mark.parametrize(
    "text, expected",
    [
        # A title match outranks a match in the body.
        ("django", ["Django for beginners", "Notes from a kitchen"]),
        # Other forms of a word match.
        ("tomato", ["Growing tomatoes"]),
        ("bake", ["Notes from a kitchen"]),
        # Part of a title or a tag matches.
        ("djan", ["Django for beginners"]),
        ("pyth", ["Django for beginners"]),
        # Author names match.
        ("musa", ["Notes from a kitchen"]),
        # Quotes and minus signs narrow the search.
        ("django -baking", ["Django for beginners"]),
        ("nothing like this", []),
        ("'; DROP TABLE --", []),
        # Only the tag "python" contains "p"; HTML tags in the body do not count.
        ("p", ["Django for beginners"]),
    ],
)
def test_search(articles, text, expected):
    assert search(text) == expected


def test_search_works_with_other_filters(articles):
    assert search("django", tags="food") == ["Notes from a kitchen"]
    assert search("django", ordering="-created_at")[0] == "Notes from a kitchen"


def test_blank_search_lists_everything(articles):
    assert len(search("")) == 3


def test_email_is_sent_by_a_celery_task(settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    from celery import current_app
    from djcelery_email.backends import CeleryEmailBackend

    current_app.conf.task_always_eager = True
    settings.CELERY_EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    EmailMessage(
        "Hi", "Body", "from@example.com", ["to@example.com"], connection=CeleryEmailBackend()
    ).send()
    assert [m.subject for m in mail.outbox] == ["Hi"]
