from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from apps.core.media_utils import convert_to_webp
from apps.wiki.models import Era, Member

User = get_user_model()


class Phase1SmokeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_members")

    def test_seed_members_is_idempotent(self):
        self.assertEqual(Member.objects.count(), 4)
        self.assertEqual(Era.objects.count(), 5)
        call_command("seed_members")
        self.assertEqual(Member.objects.count(), 4)
        self.assertEqual(Era.objects.count(), 5)

    def test_home_page_renders_site_name_and_members(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "BLINK Community")
        for name in ("JISOO", "JENNIE", "ROSÉ", "LISA"):
            self.assertContains(response, name)

    def test_custom_admin_url_and_blocked_default_admin(self):
        self.assertEqual(self.client.get("/admin/").status_code, 404)
        self.assertEqual(self.client.get("/administracion/").status_code, 404)
        backstage = self.client.get("/backstage/")
        self.assertEqual(backstage.status_code, 302)
        self.assertIn("/backstage/login/", backstage["Location"])

    def test_bias_selection_requires_auth(self):
        response = self.client.post(reverse("accounts:select_bias"), {"bias": "jisoo"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/cuentas/login/", response["Location"])

    def test_bias_selection_htmx_member_and_ot4(self):
        user = User.objects.create_user(
            username="blink_tester",
            email="blink@example.com",
            password="StrongPassword123!",
        )
        self.client.force_login(user)

        resp_member = self.client.post(
            reverse("accounts:select_bias"),
            {"bias": "jennie"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_member.status_code, 200)
        self.assertIn("HX-Trigger", resp_member)
        user.refresh_from_db()
        self.assertEqual(user.bias.slug, "jennie")
        self.assertFalse(user.is_ot4)

        resp_ot4 = self.client.post(
            reverse("accounts:select_bias"),
            {"bias": "ot4"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_ot4.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.is_ot4)
        self.assertIsNone(user.bias)

    def test_profile_and_wiki_views(self):
        user = User.objects.create_user(
            username="rose_fan",
            email="rosefan@example.com",
            password="StrongPassword123!",
        )
        self.client.force_login(user)

        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:profile_edit")).status_code, 200)
        self.assertEqual(self.client.get(reverse("wiki:home")).status_code, 200)
        self.assertEqual(
            self.client.get(reverse("wiki:member_detail", kwargs={"slug": "rose"})).status_code,
            200,
        )
        self.assertEqual(self.client.get(reverse("core:search") + "?q=jisoo").status_code, 200)

    def test_webp_conversion_utility(self):
        img_io = BytesIO()
        Image.new("RGB", (800, 600), color=(255, 0, 127)).save(img_io, format="PNG")
        uploaded = SimpleUploadedFile("sample.png", img_io.getvalue(), content_type="image/png")

        webp_file = convert_to_webp(uploaded, max_width=400, max_height=400)
        self.assertTrue(webp_file.name.endswith(".webp"))
        with Image.open(webp_file) as converted:
            self.assertEqual(converted.format, "WEBP")
            self.assertLessEqual(converted.width, 400)


class Phase5SeoAndSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_members")
        call_command("seed_discography")
        call_command("seed_engagement")
        cls.user = User.objects.create_user(
            username="seo_tester",
            email="seo@example.com",
            password="StrongPassword123!",
        )

    def setUp(self):
        from django.core.cache import cache

        cache.clear()

    def test_robots_txt_and_sitemap_xml(self):
        robots = self.client.get("/robots.txt")
        self.assertEqual(robots.status_code, 200)
        self.assertContains(robots, "Disallow: /backstage/")
        self.assertContains(robots, "Disallow: /api/")
        self.assertContains(robots, "Sitemap:")

        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertContains(sitemap, "/wiki/")
        self.assertContains(sitemap, "/galeria/")
        self.assertContains(sitemap, "/comunidad/")

    def test_open_graph_and_legal_pages(self):
        home = self.client.get(reverse("core:home"))
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, 'property="og:title"')
        self.assertContains(home, 'name="twitter:card"')
        self.assertContains(home, "og-default.webp")

        privacy = self.client.get(reverse("core:privacy"))
        self.assertEqual(privacy.status_code, 200)
        terms = self.client.get(reverse("core:terms"))
        self.assertEqual(terms.status_code, 200)
        self.assertContains(terms, "YG Entertainment")

    def test_comment_honeypot_blocks_bots(self):
        from django.contrib.contenttypes.models import ContentType
        from apps.community.models import Comment
        from apps.editorial.models import NewsArticle, PublicationStatus

        article = NewsArticle.objects.create(
            title="Noticia anti-spam",
            body="Contenido de prueba.",
            status=PublicationStatus.PUBLISHED,
        )
        ct = ContentType.objects.get_for_model(NewsArticle)
        self.client.force_login(self.user)

        resp = self.client.post(
            reverse("community:comment_create"),
            {
                "content_type_id": ct.id,
                "object_id": article.id,
                "body": "Compra barato ahora!",
                "website_hp": "https://spam-bot.example.com",
            },
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(Comment.objects.count(), 0)

    def test_auth_rate_limit_triggers_429(self):
        for _ in range(15):
            resp = self.client.post("/cuentas/login/", {"login": "nobody", "password": "wrong"})
            self.assertNotEqual(resp.status_code, 429)

        blocked = self.client.post("/cuentas/login/", {"login": "nobody", "password": "wrong"})
        self.assertEqual(blocked.status_code, 429)
