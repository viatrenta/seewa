from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.community.models import Comment, CommentReport
from apps.editorial.models import NewsArticle, PublicationStatus
from apps.wiki.models import Member

User = get_user_model()


class CommunityCommentsHtmxTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_members")
        cls.jisoo = Member.objects.get(slug="jisoo")
        cls.user_a = User.objects.create_user(
            username="blink_a",
            email="a@example.com",
            password="StrongPassword123!",
            display_name="Blink Alpha",
            bias=cls.jisoo,
        )
        cls.user_b = User.objects.create_user(
            username="blink_b",
            email="b@example.com",
            password="StrongPassword123!",
            display_name="Blink Beta",
            is_ot4=True,
        )
        cls.article = NewsArticle.objects.create(
            title="Noticia para comentar",
            body="Cuerpo de la noticia.",
            status=PublicationStatus.PUBLISHED,
        )
        cls.ct = ContentType.objects.get_for_model(NewsArticle)

    def test_comment_creation_requires_login(self):
        resp = self.client.post(
            reverse("community:comment_create"),
            {
                "content_type_id": self.ct.id,
                "object_id": self.article.id,
                "body": "Hola comunidad!",
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/cuentas/login/", resp["Location"])

    def test_htmx_comment_create_reply_and_bias_badge(self):
        self.client.force_login(self.user_a)
        resp = self.client.post(
            reverse("community:comment_create"),
            {
                "content_type_id": self.ct.id,
                "object_id": self.article.id,
                "body": "¡Qué gran noticia para todos los BLINKs!",
            },
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("HX-Trigger", resp)
        self.assertContains(resp, "Blink Alpha")
        self.assertContains(resp, "JISOO")

        parent_comment = Comment.objects.first()
        self.assertIsNotNone(parent_comment)

        # Reply as user_b (OT4)
        self.client.force_login(self.user_b)
        resp_reply = self.client.post(
            reverse("community:comment_create"),
            {
                "content_type_id": self.ct.id,
                "object_id": self.article.id,
                "parent_id": parent_comment.id,
                "body": "¡Totalmente de acuerdo!",
            },
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_reply.status_code, 200)
        self.assertContains(resp_reply, "OT4")
        self.assertEqual(parent_comment.replies.count(), 1)

    def test_htmx_comment_report_flags_comment_and_is_idempotent(self):
        comment = Comment.objects.create(
            user=self.user_a,
            content_type=self.ct,
            object_id=self.article.id,
            body="Comentario de prueba.",
        )

        # Cannot report own comment
        self.client.force_login(self.user_a)
        resp_self = self.client.post(
            reverse("community:comment_report", kwargs={"pk": comment.id}),
            {"reason": CommentReport.Reason.SPAM},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_self.status_code, 200)
        self.assertEqual(CommentReport.objects.count(), 0)

        # Report as user_b
        self.client.force_login(self.user_b)
        resp_report = self.client.post(
            reverse("community:comment_report", kwargs={"pk": comment.id}),
            {"reason": CommentReport.Reason.SPAM},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_report.status_code, 200)
        self.assertContains(resp_report, "Reportado")
        comment.refresh_from_db()
        self.assertEqual(comment.status, Comment.Status.FLAGGED)
        self.assertEqual(CommentReport.objects.count(), 1)

        # Duplicate report does not create second record
        resp_dup = self.client.post(
            reverse("community:comment_report", kwargs={"pk": comment.id}),
            {"reason": CommentReport.Reason.SPAM},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_dup.status_code, 200)
        self.assertEqual(CommentReport.objects.count(), 1)

    def test_comment_delete_permissions(self):
        comment = Comment.objects.create(
            user=self.user_a,
            content_type=self.ct,
            object_id=self.article.id,
            body="Comentario eliminable.",
        )

        # user_b cannot delete user_a's comment
        self.client.force_login(self.user_b)
        resp_forbidden = self.client.post(
            reverse("community:comment_delete", kwargs={"pk": comment.id}),
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_forbidden.status_code, 403)

        # user_a can delete own comment (soft-hidden)
        self.client.force_login(self.user_a)
        resp_ok = self.client.post(
            reverse("community:comment_delete", kwargs={"pk": comment.id}),
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp_ok.status_code, 200)
        comment.refresh_from_db()
        self.assertEqual(comment.status, Comment.Status.HIDDEN)
