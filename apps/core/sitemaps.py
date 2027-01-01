"""Dynamic XML sitemaps for BLINK Community (seewa)."""

from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.editorial.models import BlogPost, NewsArticle, PublicationStatus
from apps.engagement.models import Quiz, Tournament
from apps.media_hub.models import MediaItem
from apps.wiki.models import Album, Era, Member, Song


class StaticViewSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return [
            "core:home",
            "editorial:news_list",
            "editorial:blog_list",
            "schedule_calendar",
            "wiki:home",
            "wiki:discography",
            "media_hub:gallery_list",
            "engagement:hub",
            "engagement:poll_list",
            "engagement:tournament_list",
            "engagement:quiz_list",
            "core:privacy",
            "core:terms",
        ]

    def location(self, item):
        return reverse(item)


class NewsSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.9

    def items(self):
        return NewsArticle.objects.filter(status=PublicationStatus.PUBLISHED)

    def lastmod(self, obj):
        return obj.updated_at


class BlogSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.85

    def items(self):
        return BlogPost.objects.filter(status=PublicationStatus.PUBLISHED)

    def lastmod(self, obj):
        return obj.updated_at


class MemberSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return Member.objects.all()


class EraSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.7

    def items(self):
        return Era.objects.all()


class AlbumSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.75

    def items(self):
        return Album.objects.all()


class SongSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.7

    def items(self):
        return Song.objects.all()


class MediaSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.65

    def items(self):
        return MediaItem.objects.all()

    def lastmod(self, obj):
        return obj.created_at


class TournamentSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Tournament.objects.exclude(status=Tournament.Status.DRAFT)


class QuizSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.7

    def items(self):
        return Quiz.objects.filter(is_active=True)


SITEMAPS = {
    "static": StaticViewSitemap,
    "news": NewsSitemap,
    "blog": BlogSitemap,
    "members": MemberSitemap,
    "eras": EraSitemap,
    "albums": AlbumSitemap,
    "songs": SongSitemap,
    "media": MediaSitemap,
    "tournaments": TournamentSitemap,
    "quizzes": QuizSitemap,
}
