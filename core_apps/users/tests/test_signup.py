import importlib
import re
from urllib.parse import parse_qs, urlparse

import pytest
from allauth.account.models import EmailAddress
from django.apps import apps
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from rest_framework.test import APIClient

User = get_user_model()
AUTH = "/api/v1/auth"
PASSWORD = "correct-horse-9"


@pytest.fixture(autouse=True)
def clean_slate(db):
    cache.clear()
    yield
    cache.clear()


def register(client=None, **extra):
    data = {
        "email": "new@example.com",
        "first_name": "Buy pills",
        "last_name": "Here",
        "password1": PASSWORD,
        "password2": PASSWORD,
        **extra,
    }
    return (client or APIClient()).post(f"{AUTH}/registration/", data, format="json")


def log_in(email="new@example.com", password=PASSWORD):
    return APIClient().post(
        f"{AUTH}/login/", {"email": email, "password": password}, format="json"
    )


def emailed_key():
    url = re.search(r"https?://\S+", mail.outbox[-1].body).group()
    assert urlparse(url).path == "/confirm-email"
    return parse_qs(urlparse(url).query)["key"][0]


def confirm(key):
    return APIClient().post(
        f"{AUTH}/registration/verify-email/", {"key": key}, format="json"
    )


def test_new_account_must_confirm_its_email():
    response = register()
    assert response.status_code == 201
    assert "access_token" not in response.data
    assert not response.cookies.get("chapbook-access-token")

    refused = log_in()
    assert refused.status_code == 400
    assert refused.data["code"] == ["email_not_confirmed"]

    key = emailed_key()
    assert confirm(key).status_code == 200
    assert log_in().status_code == 200
    # A used link, or a made-up one, is refused.
    assert confirm(key).status_code == 404
    assert confirm("made-up").status_code == 404


def test_wrong_password_does_not_reveal_an_unconfirmed_account():
    register()
    assert "code" not in log_in(password="wrong").data


def test_emails_do_not_repeat_what_the_visitor_typed():
    register()
    message = mail.outbox[-1]
    html = message.alternatives[0][0]
    assert message.to == ["new@example.com"]
    assert "pills" not in message.subject + message.body + html
    assert emailed_key() in html.replace("%3A", ":")


def test_signing_up_twice_is_refused_cleanly():
    register()
    assert register().status_code == 400
    assert User.objects.count() == 1


def test_stored_password_is_hashed():
    register()
    assert User.objects.get().check_password(PASSWORD)


def test_confirmation_can_be_sent_again(monkeypatch):
    url = f"{AUTH}/registration/resend-email/"

    def resend(email):
        return APIClient().post(url, {"email": email}, format="json")

    register()
    mail.outbox.clear()
    # Not straight after the first email.
    assert resend("new@example.com").status_code == 200
    assert mail.outbox == []

    cache.clear()
    assert resend("NEW@example.com").data == {"detail": "ok"}
    assert confirm(emailed_key()).status_code == 200

    # Confirmed and unknown addresses get the same answer, and no email.
    mail.outbox.clear()
    cache.clear()
    assert resend("new@example.com").data == {"detail": "ok"}
    assert resend("nobody@example.com").data == {"detail": "ok"}
    assert mail.outbox == []


def test_resend_works_for_an_account_without_an_address_record():
    User.objects.create_superuser(
        first_name="A", last_name="B", email="boss@example.com", password=PASSWORD
    )
    assert log_in("boss@example.com").data["code"] == ["email_not_confirmed"]
    APIClient().post(
        f"{AUTH}/registration/resend-email/", {"email": "boss@example.com"}, format="json"
    )
    assert confirm(emailed_key()).status_code == 200
    assert log_in("boss@example.com").status_code == 200


def test_email_cannot_be_changed_without_confirming(normal_user):
    client = APIClient()
    client.force_authenticate(user=normal_user)
    before = normal_user.email
    client.patch(f"{AUTH}/user/", {"email": "other@example.com"}, format="json")
    normal_user.refresh_from_db()
    assert normal_user.email == before


def test_existing_people_keep_access():
    migration = importlib.import_module(
        "core_apps.users.migrations.0002_confirm_existing_emails"
    )
    register()
    User.objects.create_user(
        first_name="A", last_name="B", email="old@example.com", password=PASSWORD
    )
    migration.confirm(apps, None)
    assert EmailAddress.objects.filter(verified=True, primary=True).count() == 2
    assert log_in().status_code == 200
    assert log_in("old@example.com").status_code == 200


def test_sign_ups_are_limited_per_visitor():
    # A made-up X-Forwarded-For does not help: only the part nginx adds counts.
    def attempt(n, visitor="203.0.113.5"):
        return register(
            APIClient(HTTP_X_FORWARDED_FOR=f"10.0.0.{n}, {visitor}"),
            email=f"bot{n}@example.com",
        ).status_code

    assert [attempt(n) for n in range(11)] == [201] * 10 + [429]
    assert attempt(12, visitor="203.0.113.6") == 201


@pytest.mark.parametrize("path", ["password/reset/", "registration/resend-email/"])
def test_emails_to_one_address_are_limited(path):
    codes = [
        APIClient(HTTP_X_FORWARDED_FOR=f"203.0.113.{n}")
        .post(f"{AUTH}/{path}", {"email": "victim@example.com"}, format="json")
        .status_code
        for n in range(6)
    ]
    assert codes == [200] * 5 + [429]


def test_password_reset_email(normal_user):
    APIClient().post(
        f"{AUTH}/password/reset/", {"email": normal_user.email}, format="json"
    )
    path = urlparse(re.search(r"https?://\S+", mail.outbox[-1].body).group()).path
    _, page, uid, token = path.split("/")
    assert page == "reset-password"
    response = APIClient().post(
        f"{AUTH}/password/reset/confirm/",
        {"uid": uid, "token": token, "new_password1": "another-pass-7", "new_password2": "another-pass-7"},
        format="json",
    )
    assert response.status_code == 200
