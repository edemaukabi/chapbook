import importlib
import json

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from .models import Profile

User = get_user_model()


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


def test_a_new_profile_invents_nothing(client):
    shown = json.loads(APIClient().get("/api/v1/profiles/all/").content)["profiles"]["results"][0]
    assert [shown[k] for k in ("about_me", "city", "country")] == ["", "", ""]
    assert shown["profile_photo"] is None

    account = client.get("/api/v1/auth/user/")
    assert account.status_code == 200
    assert account.data["profile_photo"] is None
    assert client.get("/api/v1/profiles/me/").status_code == 200


def test_profile_can_be_filled_in_and_cleared_again(client, ada):
    def save(**values):
        response = client.patch("/api/v1/profiles/me/update/", values, format="multipart")
        assert response.status_code == 200, response.content
        return Profile.objects.get(user=ada)

    profile = save(about_me="I write", city="Abuja", country="Nigeria", phone_number="+2348030000000")
    assert (profile.about_me, profile.city, profile.country.code) == ("I write", "Abuja", "NG")
    profile = save(about_me="", city="", country="", phone_number="")
    assert (profile.about_me, profile.city, profile.country.code) == ("", "", "")


def test_migration_clears_only_placeholders(ada):
    ben, cy = (
        User.objects.create_user(first_name=n, last_name="B", email=f"{n}@example.com", password="x")
        for n in ("ben", "cy")
    )
    untouched = dict(
        about_me="say something about yourself",
        profile_photo="/profile_default.png",
        phone_number="+2348031234567",
        city="Lagos",
        country="NG",
    )
    Profile.objects.filter(user=ada).update(**untouched)
    Profile.objects.filter(user=ben).update(**{**untouched, "about_me": "I live here"})
    Profile.objects.filter(user=cy).delete()

    importlib.import_module(
        "core_apps.profiles.migrations.0002_blank_until_filled_in"
    ).clear_placeholders(apps, None)

    rows = dict(Profile.objects.values_list("user__first_name", "about_me"))
    assert rows == {"Ada": "", "ben": "I live here", "cy": ""}
    assert Profile.objects.get(user=ada).city == ""
    ben_profile = Profile.objects.get(user=ben)
    assert ben_profile.city == "Lagos"
    assert not ben_profile.profile_photo and not ben_profile.phone_number
