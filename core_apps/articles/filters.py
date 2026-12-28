import django_filters as filters
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.db.models import F, Q

from core_apps.articles.models import Article


SEARCH_LANGUAGE = "english"

# What a search looks through; "A" matches count most in the ranking.
SEARCH_DOCUMENT = (
    SearchVector("title", weight="A", config=SEARCH_LANGUAGE)
    + SearchVector(
        "description",
        "author__first_name",
        "author__last_name",
        weight="B",
        config=SEARCH_LANGUAGE,
    )
    + SearchVector("body", weight="C", config=SEARCH_LANGUAGE)
)


class ArticleFilter(filters.FilterSet):
    search = filters.CharFilter(method="filter_search")
    author = filters.CharFilter(field_name="author__first_name", lookup_expr="icontains")
    author_pkid = filters.NumberFilter(field_name="author__pkid")
    # Filter by profile UUID — used on the author profile page
    author_profile_id = filters.UUIDFilter(field_name="author__profile__id")
    # Exact slug lookup — used by the article detail page to find UUID from slug
    slug = filters.CharFilter(field_name="slug", lookup_expr="exact")
    title = filters.CharFilter(field_name="title", lookup_expr="icontains")
    tags = filters.CharFilter(field_name="tags__name", lookup_expr="iexact")
    created_at = filters.DateFromToRangeFilter(field_name="created_at")
    updated_at = filters.DateFromToRangeFilter(field_name="updated_at")

    def filter_search(self, queryset, name, value):
        """Full-text search, best match first. Part of a title or tag also matches."""
        query = SearchQuery(value, search_type="websearch", config=SEARCH_LANGUAGE)
        tagged = Article.objects.filter(tags__name__icontains=value).values("pk")
        return (
            queryset.annotate(document=SEARCH_DOCUMENT)
            .filter(Q(document=query) | Q(title__icontains=value) | Q(pk__in=tagged))
            .annotate(search_rank=SearchRank(F("document"), query))
            .order_by("-search_rank", "-created_at")
        )

    class Meta:
        model = Article
        fields = [
            "search",
            "author",
            "author_pkid",
            "author_profile_id",
            "slug",
            "title",
            "tags",
            "created_at",
            "updated_at",
        ]
