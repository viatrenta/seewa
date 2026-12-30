from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from apps.media_hub.models import MediaItem
from apps.wiki.models import Era, Member


def _make_png_file(name="gallery.png") -> SimpleUploadedFile:
    buf = BytesIO()
    Image.new("RGB", (900, 675), color=(244, 167, 187)).save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


class MediaHubAndGlobalSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_members")
        call_command("seed_discography")
        cls.jennie = Member.objects.get(slug="jennie")
        cls.lisa = Member.objects.get(slug="lisa")
        cls.born_pink = Era.objects.get(slug="born-pink")
        cls.the_album = Era.objects.get(slug="the-album")

        cls.photo_item = MediaItem.objects.create(
            title="Jennie en Coachella",
            media_type=MediaItem.MediaType.IMAGE_UPLOAD,
            image_file=_make_png_file("jennie_coachella.png"),
            caption="Presentación inolvidable en el escenario principal.",
            year=2023,
            era=cls.born_pink,
        )
        cls.photo_item.members.add(cls.jennie)

        cls.video_item = MediaItem.objects.create(
            title="Lisa Dance Performance Special",
            media_type=MediaItem.MediaType.VIDEO_EMBED,
            external_url="https://www.youtube.com/watch?v=gQlMMD8auMs",
            caption="Coreografía oficial en estudio.",
            year=2020,
            era=cls.the_album,
        )
        cls.video_item.members.add(cls.lisa)

    def test_uploaded_gallery_image_converts_to_webp(self):
        self.assertTrue(self.photo_item.image_file.name.endswith(".webp"))

    def test_video_embed_extracts_provider_id_and_facade_urls(self):
        self.assertEqual(self.video_item.embed_provider, MediaItem.EmbedProvider.YOUTUBE)
        self.assertEqual(self.video_item.embed_id, "gQlMMD8auMs")
        self.assertIn("youtube-nocookie.com/embed/gQlMMD8auMs", self.video_item.embed_iframe_url)
        self.assertIn("i.ytimg.com/vi/gQlMMD8auMs/hqdefault.jpg", self.video_item.display_image_url)

    def test_gallery_htmx_filters_by_member_year_era_and_type(self):
        # Full page renders both items
        resp_all = self.client.get(reverse("media_hub:gallery_list"))
        self.assertEqual(resp_all.status_code, 200)
        self.assertContains(resp_all, self.photo_item.title)
        self.assertContains(resp_all, self.video_item.title)

        # HTMX filter by member=jennie
        resp_jennie = self.client.get(
            reverse("media_hub:gallery_list") + "?integrante=jennie",
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_jennie.status_code, 200)
        self.assertContains(resp_jennie, self.photo_item.title)
        self.assertNotContains(resp_jennie, self.video_item.title)
        # HTMX partial must not wrap full HTML document
        self.assertNotContains(resp_jennie, "<!DOCTYPE html>")

        # HTMX filter by tipo=videos and anio=2020
        resp_vid = self.client.get(
            reverse("media_hub:gallery_list") + "?tipo=videos&anio=2020",
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_vid.status_code, 200)
        self.assertContains(resp_vid, self.video_item.title)
        self.assertNotContains(resp_vid, self.photo_item.title)

    def test_media_detail_and_home_gallery_preview(self):
        detail_resp = self.client.get(self.video_item.get_absolute_url())
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, self.video_item.title)
        self.assertContains(detail_resp, "Comentarios")

        home_resp = self.client.get(reverse("core:home"))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, self.photo_item.title)

    def test_global_search_covers_wiki_discography_and_gallery(self):
        resp_song = self.client.get(reverse("core:search") + "?q=Shut Down")
        self.assertEqual(resp_song.status_code, 200)
        self.assertContains(resp_song, "Shut Down")

        resp_gallery = self.client.get(reverse("core:search") + "?q=Coachella")
        self.assertEqual(resp_gallery.status_code, 200)
        self.assertContains(resp_gallery, self.photo_item.title)
