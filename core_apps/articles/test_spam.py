import importlib
import json

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from .html import clean_article_html
from .models import Article

User = get_user_model()


@pytest.fixture(autouse=True)
def clean_slate(db):
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def ada(db):
    return User.objects.create_user(
        first_name="Ada", last_name="Obi", email="ada@example.com", password="x"
    )


@pytest.fixture
def client(ada):
    client = APIClient()
    client.force_authenticate(user=ada)
    return client


def post(client, body="<p>Hello</p>", title="Title"):
    return client.post(
        "/api/v1/articles/",
        {"title": title, "description": "About", "body": body, "tags": ["a"]},
        format="json",
    )


def test_links_earn_nothing_from_search_engines(client):
    body = '<p><a target="_blank" rel="dofollow" href="https://shop.example">x</a></p>'
    saved = post(client, body).data["body"]
    assert 'rel="nofollow ugc noopener noreferrer"' in saved
    assert "dofollow\"" not in saved.replace("nofollow", "")
    assert 'target="_blank"' in saved


@pytest.mark.parametrize(
    "bad",
    [
        "<script>alert(1)</script>",
        '<img src=x onerror="alert(1)">',
        '<a href="javascript:alert(1)">x</a>',
        '<p onclick="alert(1)">x</p>',
        '<iframe src="https://evil.example"></iframe>',
        '<p style="position:fixed;background:url(https://evil.example)">x</p>',
    ],
)
def test_unsafe_html_is_removed(client, bad):
    saved = post(client, "<p>Hello</p>" + bad).data["body"]
    for word in ("alert", "evil", "script", "position", "<img"):
        assert word not in saved


def test_everything_the_editor_makes_is_kept():
    body = (
        '<h2 style="text-align:center">A</h2><p>b <strong>c</strong> <em>d</em> <u>e</u> '
        '<s>f</s><sub>g</sub><sup>h</sup><br>i</p><hr><ol start="3"><li><p>j</p></li></ol>'
        "<ul><li><p>k</p></li></ul><blockquote><p>l</p></blockquote>"
        '<pre><code class="language-js">m &lt; n</code></pre>'
    )
    assert clean_article_html(body) == body
    marked = clean_article_html(
        '<p><span style="color: rgb(124, 111, 255); font-size: 20px">x</span>'
        '<mark data-color="#f59e0b" style="background-color: #f59e0b; color: inherit">y</mark></p>'
    )
    for part in ("124", "20px", 'data-color="#f59e0b"', "background-color", "inherit"):
        assert part in marked


def test_an_article_needs_text(client):
    for body in ("<p></p>", "<script>x</script>", "<p>&nbsp;</p>"):
        assert post(client, body).status_code == 400


def test_existing_articles_are_cleaned(ada):
    article = Article.objects.create(author=ada, title="t", description="d", body="x")
    Article.objects.filter(pk=article.pk).update(body="<p>x</p><script>y</script>")
    importlib.import_module(
        "core_apps.articles.migrations.0002_clean_existing_articles"
    ).clean(apps, None)
    article.refresh_from_db()
    assert article.body == "<p>x</p>"


def test_posting_is_limited_but_reading_is_not(client):
    codes = [post(client, title=f"T{n}").status_code for n in range(21)]
    assert codes == [201] * 20 + [429]
    assert client.get("/api/v1/articles/").status_code == 200


def test_comments_are_limited(client, ada):
    article = Article.objects.create(author=ada, title="t", description="d", body="x")
    url = f"/api/v1/responses/article/{article.id}/"
    codes = [client.post(url, {"content": "hi"}, format="json").status_code for _ in range(31)]
    assert codes == [201] * 30 + [429]


def test_private_details_are_not_public(client, ada):
    article = Article.objects.create(author=ada, title="t", description="d", body="x")
    ben = User.objects.create_user(
        first_name="Ben", last_name="Musa", email="ben@example.com", password="x"
    )
    ben.profile.follow(ada.profile)
    follower = APIClient()
    follower.force_authenticate(user=ben)

    pages = [
        APIClient().get("/api/v1/articles/"),
        APIClient().get(f"/api/v1/articles/{article.id}/"),
        APIClient().get("/api/v1/profiles/all/"),
        follower.get("/api/v1/profiles/me/following/"),
        client.get("/api/v1/profiles/me/followers/"),
    ]
    for page in pages:
        assert page.status_code == 200
        text = page.content.decode()
        assert "Ada" in text or "Ben" in text
        for private in ("@example.com", "phone_number", "gender"):
            assert private not in text

    own = json.loads(client.get("/api/v1/profiles/me/").content)["profile"]
    assert own["email"] == "ada@example.com"
    assert "phone_number" in own and "gender" in own
