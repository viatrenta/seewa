import json
from io import BytesIO
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.editorial.markdown_utils import render_safe_markdown
from apps.editorial.models import BlogPost, Category, NewsArticle, PublicationStatus
from apps.wiki.models import Member

User = get_user_model()


def _make_png_bytes(width=800, height=450) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (width, height), color=(255, 0, 127)).save(buf, format="PNG")
    return buf.getvalue()


class EditorialViewsAndMarkdownTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_members")
        cls.author = User.objects.create_user(
            username="editor_blink",
            email="editor@example.com",
            password="StrongPassword123!",
            display_name="Editor BLINK",
        )
        cls.news_cat = Category.objects.create(name="Tour", kind=Category.Kind.NEWS)
        cls.blog_cat = Category.objects.create(name="Teorías", kind=Category.Kind.BLOG)
        cls.lisa = Member.objects.get(slug="lisa")

        cls.hero_news = NewsArticle.objects.create(
            title="BLACKPINK anuncia gira mundial 2026",
            summary="Nuevas fechas confirmadas en estadios.",
            body="## Detalles\n\nSe confirmaron **nuevas fechas**.",
            category=cls.news_cat,
            status=PublicationStatus.PUBLISHED,
            is_featured=True,
            author=cls.author,
        )
        cls.hero_news.related_members.add(cls.lisa)

        cls.draft_news = NewsArticle.objects.create(
            title="Borrador secreto sin publicar",
            body="Contenido en revisión.",
            status=PublicationStatus.DRAFT,
            author=cls.author,
        )

        cls.blog_post = BlogPost.objects.create(
            title="Análisis simbólico de Pink Venom",
            excerpt="Exploramos las referencias visuales y musicales del MV.",
            body=" ".join(["BLACKPINK"] * 250),
            category=cls.blog_cat,
            status=PublicationStatus.PUBLISHED,
            author=cls.author,
        )
        cls.blog_post.related_members.add(cls.lisa)

    def test_markdown_sanitization_blocks_xss(self):
        dirty = (
            "## Título seguro\n\n"
            "<script>alert('xss')</script>"
            "[Click](javascript:alert(1)) "
            "[Sitio](https://example.com)"
        )
        html = str(render_safe_markdown(dirty))
        self.assertIn("<h2>Título seguro</h2>", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("javascript:", html)
        self.assertIn('rel="noopener noreferrer nofollow"', html)

    def test_news_list_and_detail_visibility(self):
        resp = self.client.get(reverse("editorial:news_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.hero_news.title)
        self.assertNotContains(resp, self.draft_news.title)

        detail_pub = self.client.get(self.hero_news.get_absolute_url())
        self.assertEqual(detail_pub.status_code, 200)
        self.assertContains(detail_pub, "nuevas fechas")

        detail_draft = self.client.get(self.draft_news.get_absolute_url())
        self.assertEqual(detail_draft.status_code, 404)

    def test_blog_list_detail_and_reading_time(self):
        self.assertEqual(self.blog_post.reading_time_minutes, 2)
        resp = self.client.get(reverse("editorial:blog_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.blog_post.title)

        detail = self.client.get(self.blog_post.get_absolute_url())
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "2 min de lectura")

    def test_home_connects_hero_and_community_highlights(self):
        resp = self.client.get(reverse("core:home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.hero_news.title)
        self.assertContains(resp, self.blog_post.title)

    def test_search_includes_news_and_blog(self):
        resp = self.client.get(reverse("core:search") + "?q=Pink Venom")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.blog_post.title)

    def test_news_uploaded_image_converts_to_webp(self):
        uploaded = SimpleUploadedFile("cover.png", _make_png_bytes(), content_type="image/png")
        article = NewsArticle.objects.create(
            title="Noticia con portada PNG",
            body="Cuerpo de prueba.",
            featured_image=uploaded,
            status=PublicationStatus.PUBLISHED,
        )
        self.assertTrue(article.featured_image.name.endswith(".webp"))


@override_settings(N8N_API_KEY="super-secret-n8n-key")
class N8nIngestApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_members")

    def test_ingest_rejects_missing_or_invalid_key(self):
        payload = {"title": "Sin auth", "body": "Prueba"}
        resp = self.client.post(
            "/api/v1/news/ingest/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 401)

        resp_bad = self.client.post(
            "/api/v1/news/ingest/",
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_API_KEY="wrong-key",
        )
        self.assertEqual(resp_bad.status_code, 401)

    def test_ingest_success_with_api_key_and_idempotency(self):
        payload = {
            "title": "Jisoo protagoniza nueva campaña global",
            "summary": "La cantante fue presentada como embajadora.",
            "body": "Detalles de la nueva campaña internacional.",
            "source_name": "Soompi",
            "source_url": "https://soompi.example.com/jisoo-campana-2026",
            "tags": ["Moda", "Jisoo"],
            "related_members": ["jisoo"],
        }

        resp1 = self.client.post(
            "/api/v1/news/ingest/",
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_API_KEY="super-secret-n8n-key",
        )
        self.assertEqual(resp1.status_code, 201)
        data1 = resp1.json()
        self.assertTrue(data1["created"])
        self.assertFalse(data1["duplicate"])
        self.assertEqual(data1["status"], "draft")
        self.assertEqual(NewsArticle.objects.count(), 1)

        article = NewsArticle.objects.get(pk=data1["id"])
        self.assertEqual(article.tags.count(), 2)
        self.assertEqual(list(article.related_members.values_list("slug", flat=True)), ["jisoo"])

        # Second call with same source_url must be idempotent (200, no duplicate)
        resp2 = self.client.post(
            "/api/v1/news/ingest/",
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer super-secret-n8n-key",
        )
        self.assertEqual(resp2.status_code, 200)
        data2 = resp2.json()
        self.assertFalse(data2["created"])
        self.assertTrue(data2["duplicate"])
        self.assertEqual(data2["id"], data1["id"])
        self.assertEqual(NewsArticle.objects.count(), 1)

    @patch("apps.editorial.services.socket.getaddrinfo")
    @patch("apps.editorial.services.httpx.Client")
    def test_ingest_downloads_and_converts_image_to_webp(self, mock_client_cls, mock_getaddrinfo):
        mock_getaddrinfo.return_value = [(2, 1, 6, "", ("93.184.216.34", 443))]

        png_bytes = _make_png_bytes()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.url = "https://cdn.example.com/photo.png"
        mock_response.headers = {
            "content-type": "image/png",
            "content-length": str(len(png_bytes)),
        }
        mock_response.iter_bytes.return_value = [png_bytes]

        mock_stream_ctx = MagicMock()
        mock_stream_ctx.__enter__.return_value = mock_response
        mock_client = MagicMock()
        mock_client.stream.return_value = mock_stream_ctx
        mock_client_cls.return_value.__enter__.return_value = mock_client

        payload = {
            "title": "Rosé lanza sesión acústica especial",
            "body": "Interpretación en vivo de su último sencillo.",
            "source_url": "https://example.com/rose-acoustic",
            "featured_image_url": "https://cdn.example.com/photo.png",
            "status": "published",
        }
        resp = self.client.post(
            "/api/v1/news/ingest/",
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_API_KEY="super-secret-n8n-key",
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertTrue(data["image_downloaded"])
        self.assertIsNone(data["image_warning"])

        article = NewsArticle.objects.get(pk=data["id"])
        self.assertTrue(article.featured_image.name.endswith(".webp"))

    def test_ingest_is_fault_tolerant_when_image_fails_or_is_private_ip(self):
        payload = {
            "title": "Noticia con imagen privada bloqueada",
            "body": "Debe guardarse el borrador aunque la imagen falle.",
            "source_url": "https://example.com/ssrf-test",
            "featured_image_url": "http://127.0.0.1:8080/secret.png",
        }
        resp = self.client.post(
            "/api/v1/news/ingest/",
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_API_KEY="super-secret-n8n-key",
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertTrue(data["created"])
        self.assertFalse(data["image_downloaded"])
        self.assertTrue(bool(data["image_warning"]))
        self.assertEqual(NewsArticle.objects.count(), 1)
