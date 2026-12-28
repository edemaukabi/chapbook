import nh3

# What the article editor can produce. Anything else is removed.
ALLOWED_TAGS = {
    "p", "br", "hr", "h1", "h2", "h3", "h4", "h5", "h6",
    "strong", "b", "em", "i", "u", "s", "sub", "sup", "mark", "span",
    "ul", "ol", "li", "blockquote", "pre", "code", "a",
}
ALLOWED_ATTRIBUTES = {
    "*": {"style"},
    "a": {"href", "target"},
    "code": {"class"},
    "mark": {"data-color"},
    "ol": {"start"},
}
ALLOWED_STYLES = {"color", "background-color", "font-size", "text-align"}


def clean_article_html(html):
    """Remove unsafe HTML, and tell search engines not to credit the links."""
    return nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        filter_style_properties=ALLOWED_STYLES,
        url_schemes={"http", "https", "mailto"},
        link_rel="nofollow ugc noopener noreferrer",
    )


def has_text(html):
    return bool(nh3.clean(html, tags=set()).replace("&nbsp;", " ").replace("\xa0", " ").strip())
