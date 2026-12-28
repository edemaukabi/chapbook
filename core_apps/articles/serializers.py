import json as _json

from rest_framework import serializers

from core_apps.articles.html import clean_article_html, has_text
from core_apps.articles.models import Article, ArticleView, Clap
from core_apps.bookmarks.models import Bookmark
from core_apps.bookmarks.serializers import BookmarkSerializer
from core_apps.profiles.serializers import PublicProfileSerializer


class TagListField(serializers.Field):
    """
    Handles tags from JSON bodies (list) and multipart forms (JSON-encoded string).
    """

    def to_representation(self, value):
        return [tag.name for tag in value.all()]

    def to_internal_value(self, data):
        if isinstance(data, str):
            try:
                data = _json.loads(data)
            except (_json.JSONDecodeError, ValueError):
                data = [data] if data.strip() else []

        if not isinstance(data, list):
            raise serializers.ValidationError("Tags must be a list.")

        result = []
        for tag in data:
            tag = str(tag).strip().lower()
            if tag and tag not in result:
                result.append(tag)
        return result


class ArticleSerializer(serializers.ModelSerializer):
    author_info = PublicProfileSerializer(source="author.profile", read_only=True)
    estimated_reading_time = serializers.ReadOnlyField()
    tags = TagListField()
    views = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    bookmarks = serializers.SerializerMethodField()
    bookmarks_count = serializers.SerializerMethodField()
    claps_count = serializers.SerializerMethodField()
    responses_count = serializers.SerializerMethodField()
    created_at = serializers.SerializerMethodField()
    updated_at = serializers.SerializerMethodField()
    # write_only so super().to_representation() skips it entirely —
    # we add the URL ourselves below with a safe try/except
    banner_image = serializers.ImageField(required=False, allow_null=True, write_only=True)

    def validate_body(self, value):
        value = clean_article_html(value)
        if not has_text(value):
            raise serializers.ValidationError("Article body is required.")
        return value

    def get_average_rating(self, obj):
        return obj.average_rating()

    def get_responses_count(self, obj):
        return obj.responses.count()

    def get_claps_count(self, obj):
        return obj.claps.count()

    def get_bookmarks(self, obj):
        return BookmarkSerializer(Bookmark.objects.filter(article=obj), many=True).data

    def get_bookmarks_count(self, obj):
        return Bookmark.objects.filter(article=obj).count()

    def get_views(self, obj):
        return ArticleView.objects.filter(article=obj).count()

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        try:
            rep["banner_image"] = instance.banner_image.url if instance.banner_image else None
        except Exception:
            rep["banner_image"] = None
        return rep

    def get_created_at(self, obj):
        return obj.created_at.strftime("%m/%d/%Y, %H:%M:%S")

    def get_updated_at(self, obj):
        return obj.updated_at.strftime("%m/%d/%Y, %H:%M:%S")

    def create(self, validated_data):
        tags = validated_data.pop("tags", [])
        article = Article.objects.create(**validated_data)
        article.tags.set(tags)
        return article

    def update(self, instance, validated_data):
        tags = validated_data.pop("tags", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if tags is not None:
            instance.tags.set(tags)
        return instance

    class Meta:
        model = Article
        fields = [
            "id",
            "title",
            "slug",
            "tags",
            "estimated_reading_time",
            "author_info",
            "views",
            "description",
            "body",
            "banner_image",
            "average_rating",
            "bookmarks_count",
            "claps_count",
            "bookmarks",
            "responses_count",
            "created_at",
            "updated_at",
        ]


class ClapSerializer(serializers.ModelSerializer):
    article_title = serializers.CharField(source="article.title", read_only=True)
    user_first_name = serializers.CharField(source="user.first_name", read_only=True)

    class Meta:
        model = Clap
        fields = ["id", "user_first_name", "article_title"]
