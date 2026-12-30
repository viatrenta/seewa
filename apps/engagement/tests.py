from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import UserBadge
from apps.community.models import Comment, LiveEvent
from apps.engagement.models import (
    Poll,
    PollVote,
    Quiz,
    QuizAttempt,
    Tournament,
    TournamentMatchup,
    TournamentVote,
)

User = get_user_model()


class EngagementAndLiveEventTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_members")
        call_command("seed_discography")
        call_command("seed_engagement")
        cls.user = User.objects.create_user(
            username="blink_engaged",
            email="engaged@example.com",
            password="StrongPassword123!",
            display_name="BLINK Fan",
        )

    def test_seed_engagement_is_idempotent(self):
        self.assertEqual(Poll.objects.count(), 1)
        self.assertEqual(Tournament.objects.count(), 1)
        self.assertEqual(Quiz.objects.count(), 1)
        call_command("seed_engagement")
        self.assertEqual(Poll.objects.count(), 1)
        self.assertEqual(Tournament.objects.count(), 1)
        self.assertEqual(Quiz.objects.count(), 1)

    def test_community_hub_and_home_poll_widget(self):
        hub_resp = self.client.get(reverse("engagement:hub"))
        self.assertEqual(hub_resp.status_code, 200)
        self.assertContains(hub_resp, "Batalla de Himnos BLACKPINK")
        self.assertContains(hub_resp, "Trivia Esencial BLINK")

        home_resp = self.client.get(reverse("core:home"))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, "¿Cuál es tu era musical favorita de BLACKPINK?")

    def test_poll_htmx_voting_unique_per_user(self):
        poll = Poll.objects.get(slug="era-favorita-blackpink")
        option = poll.options.first()

        # Anonymous user redirected to login
        anon_resp = self.client.post(
            reverse("engagement:poll_vote", kwargs={"slug": poll.slug}),
            {"option_id": option.id},
        )
        self.assertEqual(anon_resp.status_code, 302)

        # Authenticated vote via HTMX
        self.client.force_login(self.user)
        resp1 = self.client.post(
            reverse("engagement:poll_vote", kwargs={"slug": poll.slug}),
            {"option_id": option.id},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp1.status_code, 200)
        self.assertIn("HX-Trigger", resp1)
        self.assertContains(resp1, "100%")
        self.assertEqual(PollVote.objects.filter(poll=poll, user=self.user).count(), 1)

        # Duplicate vote does not create a second vote
        other_option = poll.options.last()
        resp2 = self.client.post(
            reverse("engagement:poll_vote", kwargs={"slug": poll.slug}),
            {"option_id": other_option.id},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(PollVote.objects.filter(poll=poll, user=self.user).count(), 1)

    def test_tournament_detail_and_htmx_matchup_vote(self):
        tournament = Tournament.objects.get(slug="batalla-himnos-blackpink")
        matchup = TournamentMatchup.objects.filter(round__tournament=tournament).first()
        self.assertIsNotNone(matchup)

        detail_resp = self.client.get(tournament.get_absolute_url())
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, matchup.song_a.title)

        self.client.force_login(self.user)
        vote_resp = self.client.post(
            reverse("engagement:matchup_vote", kwargs={"matchup_id": matchup.id}),
            {"song_id": matchup.song_a_id},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(vote_resp.status_code, 200)
        self.assertIn("HX-Trigger", vote_resp)
        self.assertEqual(TournamentVote.objects.filter(matchup=matchup, user=self.user).count(), 1)

        # Second vote on same matchup is ignored
        self.client.post(
            reverse("engagement:matchup_vote", kwargs={"matchup_id": matchup.id}),
            {"song_id": matchup.song_b_id},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(TournamentVote.objects.filter(matchup=matchup, user=self.user).count(), 1)

    def test_quiz_awards_points_unlocks_badge_and_prevents_farming(self):
        quiz = Quiz.objects.get(slug="trivia-esencial-blink")
        self.client.force_login(self.user)

        post_data = {}
        for q in quiz.questions.prefetch_related("choices"):
            correct = q.choices.filter(is_correct=True).first()
            post_data[f"question_{q.id}"] = str(correct.id)

        resp = self.client.post(
            reverse("engagement:quiz_submit", kwargs={"slug": quiz.slug}),
            post_data,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "5 / 5 aciertos (100%)")
        self.assertContains(resp, "Trivia Master BLINK")

        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 100)
        self.assertTrue(
            UserBadge.objects.filter(user=self.user, badge__slug="trivia-master-blink").exists()
        )

        # Re-submitting same quiz must not award extra points
        self.client.post(
            reverse("engagement:quiz_submit", kwargs={"slug": quiz.slug}),
            post_data,
        )
        self.user.refresh_from_db()
        self.assertEqual(self.user.points, 100)
        self.assertEqual(QuizAttempt.objects.filter(quiz=quiz, user=self.user).count(), 2)

        # Profile reflects points & unlocked badge
        profile_resp = self.client.get(reverse("accounts:profile"))
        self.assertEqual(profile_resp.status_code, 200)
        self.assertContains(profile_resp, "Trivia Master BLINK")

    def test_live_event_banner_is_conditional_and_polling_feed_works(self):
        # No active event -> banner absent
        home_no_event = self.client.get(reverse("core:home"))
        self.assertNotContains(home_no_event, "Comeback Watch Party")

        # Activate LiveEvent -> banner appears on Home
        event = LiveEvent.objects.create(
            title="Comeback Watch Party",
            slug="comeback-watch-party",
            description="Cuenta regresiva oficial con toda la comunidad.",
            starts_at=timezone.now() + timedelta(hours=2),
            is_active=True,
        )
        home_with_event = self.client.get(reverse("core:home"))
        self.assertContains(home_with_event, "Comeback Watch Party")

        # Detail page and HTMX polling feed
        detail_resp = self.client.get(event.get_absolute_url())
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, "every 12s")

        # Post live reaction with live_mode=1
        self.client.force_login(self.user)
        ct = ContentType.objects.get_for_model(LiveEvent)
        post_resp = self.client.post(
            reverse("community:comment_create"),
            {
                "content_type_id": ct.id,
                "object_id": event.id,
                "body": "¡Qué emoción por el estreno!",
                "live_mode": "1",
            },
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(post_resp.status_code, 200)
        self.assertContains(post_resp, "¡Qué emoción por el estreno!")
        self.assertEqual(Comment.objects.filter(content_type=ct, object_id=event.id).count(), 1)

        feed_resp = self.client.get(reverse("community:live_event_feed", kwargs={"slug": event.slug}))
        self.assertEqual(feed_resp.status_code, 200)
        self.assertContains(feed_resp, "¡Qué emoción por el estreno!")
