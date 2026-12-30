from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.wiki.models import Album, Song, extract_youtube_id


class WikiPhase3Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_members")
        call_command("seed_discography")

    def test_seed_discography_is_idempotent(self):
        self.assertEqual(Album.objects.count(), 5)
        self.assertEqual(Song.objects.count(), 10)
        call_command("seed_discography")
        self.assertEqual(Album.objects.count(), 5)
        self.assertEqual(Song.objects.count(), 10)

    def test_youtube_id_extraction_variants(self):
        self.assertEqual(
            extract_youtube_id("https://www.youtube.com/watch?v=gQlMMD8auMs"),
            "gQlMMD8auMs",
        )
        self.assertEqual(
            extract_youtube_id("https://youtu.be/POe9SOEKotk?si=test"),
            "POe9SOEKotk",
        )
        self.assertEqual(
            extract_youtube_id("https://www.youtube.com/shorts/ioNng23DkIM"),
            "ioNng23DkIM",
        )

    def test_wiki_views_navigation(self):
        self.assertEqual(self.client.get(reverse("wiki:home")).status_code, 200)
        self.assertEqual(
            self.client.get(reverse("wiki:era_detail", kwargs={"slug": "born-pink"})).status_code,
            200,
        )

        disc_resp = self.client.get(reverse("wiki:discography"))
        self.assertEqual(disc_resp.status_code, 200)
        self.assertContains(disc_resp, "BORN PINK")
        self.assertContains(disc_resp, "THE ALBUM")

        # Filter discography by type
        studio_resp = self.client.get(reverse("wiki:discography") + "?tipo=studio")
        self.assertEqual(studio_resp.status_code, 200)
        self.assertContains(studio_resp, "BORN PINK")
        self.assertNotContains(studio_resp, "SQUARE ONE")

        # Album detail
        album_resp = self.client.get(reverse("wiki:album_detail", kwargs={"slug": "born-pink"}))
        self.assertEqual(album_resp.status_code, 200)
        self.assertContains(album_resp, "Pink Venom")
        self.assertContains(album_resp, "Shut Down")

        # Song detail with duration and MV facade (no eager iframe)
        song = Song.objects.get(slug="pink-venom")
        self.assertEqual(song.duration_display, "3:06")
        song_resp = self.client.get(song.get_absolute_url())
        self.assertEqual(song_resp.status_code, 200)
        self.assertContains(song_resp, "3:06")
        self.assertContains(song_resp, "gQlMMD8auMs")
