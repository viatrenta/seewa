import json

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, F, Max
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import Badge, UserBadge
from apps.community.models import LiveEvent
from apps.core.security import rate_limit

from .models import (
    Poll,
    PollOption,
    PollVote,
    Quiz,
    QuizAttempt,
    Tournament,
    TournamentMatchup,
    TournamentVote,
)


def _hx_toast(response, message: str, level: str = "info"):
    response["HX-Trigger"] = json.dumps({"showToast": {"message": message, "level": level}})
    return response


def _award_participation_badge(user):
    badge = Badge.objects.filter(slug="blink-participante").first()
    if badge:
        UserBadge.objects.get_or_create(user=user, badge=badge)


def build_poll_state(poll: Poll, user) -> dict:
    """Build poll options with vote counts, percentages, and user's vote status."""
    options = list(poll.options.annotate(votes_count=Count("votes")).order_by("order", "id"))
    total_votes = sum(opt.votes_count for opt in options)

    user_vote_option_id = None
    if user and user.is_authenticated:
        user_vote_option_id = (
            PollVote.objects.filter(poll=poll, user=user)
            .values_list("option_id", flat=True)
            .first()
        )

    enriched_options = []
    for opt in options:
        pct = round((opt.votes_count / total_votes) * 100) if total_votes else 0
        enriched_options.append(
            {
                "id": opt.id,
                "text": opt.text,
                "votes_count": opt.votes_count,
                "percentage": pct,
                "is_user_choice": opt.id == user_vote_option_id,
            }
        )

    return {
        "poll": poll,
        "options": enriched_options,
        "total_votes": total_votes,
        "user_voted": user_vote_option_id is not None,
        "is_open": poll.is_open,
    }


def build_matchup_state(matchup: TournamentMatchup, user) -> dict:
    """Build 1v1 matchup vote counts, percentages, and user's choice."""
    counts = dict(
        matchup.votes.values("selected_song_id")
        .annotate(total=Count("id"))
        .values_list("selected_song_id", "total")
    )
    votes_a = counts.get(matchup.song_a_id, 0)
    votes_b = counts.get(matchup.song_b_id, 0)
    total = votes_a + votes_b
    pct_a = round((votes_a / total) * 100) if total else 0
    pct_b = (100 - pct_a) if total else 0

    user_song_id = None
    if user and user.is_authenticated:
        user_song_id = (
            TournamentVote.objects.filter(matchup=matchup, user=user)
            .values_list("selected_song_id", flat=True)
            .first()
        )

    return {
        "matchup": matchup,
        "votes_a": votes_a,
        "votes_b": votes_b,
        "total_votes": total,
        "pct_a": pct_a,
        "pct_b": pct_b,
        "user_song_id": user_song_id,
        "is_open": matchup.round.is_voting_open,
    }


# ==============================================================================
# Hub /comunidad/
# ==============================================================================
def community_hub_view(request):
    live_events = list(LiveEvent.objects.filter(is_active=True)[:2])
    polls = list(Poll.objects.filter(is_active=True)[:4])
    poll_states = [build_poll_state(p, request.user) for p in polls]
    tournaments = list(
        Tournament.objects.exclude(status=Tournament.Status.DRAFT)
        .select_related("champion_song")
        .prefetch_related("rounds")[:4]
    )
    quizzes = list(
        Quiz.objects.filter(is_active=True)
        .select_related("badge")
        .annotate(questions_count=Count("questions"))[:6]
    )

    return render(
        request,
        "engagement/community_hub.html",
        {
            "live_events": live_events,
            "poll_states": poll_states,
            "tournaments": tournaments,
            "quizzes": quizzes,
        },
    )


# ==============================================================================
# Encuestas
# ==============================================================================
def poll_list_view(request):
    polls = list(Poll.objects.all())
    poll_states = [build_poll_state(p, request.user) for p in polls]
    return render(
        request,
        "engagement/poll_list.html",
        {
            "poll_states": poll_states,
        },
    )


@login_required
@require_POST
@rate_limit("poll_vote", limit=20, period_seconds=60)
def poll_vote_view(request, slug: str):
    poll = get_object_or_404(Poll, slug=slug)
    option_id = request.POST.get("option_id", "").strip()
    if not option_id.isdigit():
        return HttpResponseBadRequest("Opción inválida.")

    option = get_object_or_404(PollOption, pk=int(option_id), poll=poll)

    if not poll.is_open:
        state = build_poll_state(poll, request.user)
        response = render(request, "engagement/partials/poll_card.html", {"state": state})
        return _hx_toast(response, "Esta encuesta ya está cerrada.", "warning")

    _, created = PollVote.objects.get_or_create(
        poll=poll,
        user=request.user,
        defaults={"option": option},
    )
    if created:
        _award_participation_badge(request.user)

    state = build_poll_state(poll, request.user)
    if getattr(request, "htmx", False):
        response = render(request, "engagement/partials/poll_card.html", {"state": state})
        msg = "¡Voto registrado!" if created else "Ya habías votado en esta encuesta."
        return _hx_toast(response, msg, "success" if created else "info")

    return redirect("engagement:poll_list")


# ==============================================================================
# Torneos de Canciones
# ==============================================================================
def tournament_list_view(request):
    tournaments = (
        Tournament.objects.exclude(status=Tournament.Status.DRAFT)
        .select_related("champion_song")
        .prefetch_related("rounds")
    )
    return render(
        request,
        "engagement/tournament_list.html",
        {
            "tournaments": tournaments,
        },
    )


def tournament_detail_view(request, slug: str):
    qs = Tournament.objects.select_related("champion_song").prefetch_related(
        "rounds__matchups__song_a__album",
        "rounds__matchups__song_b__album",
        "rounds__matchups__winner",
    )
    if not request.user.is_staff:
        qs = qs.exclude(status=Tournament.Status.DRAFT)
    tournament = get_object_or_404(qs, slug=slug)

    rounds_data = []
    for rnd in tournament.rounds.all():
        matchups_states = [build_matchup_state(m, request.user) for m in rnd.matchups.all()]
        rounds_data.append(
            {
                "round": rnd,
                "matchups": matchups_states,
            }
        )

    return render(
        request,
        "engagement/tournament_detail.html",
        {
            "tournament": tournament,
            "rounds_data": rounds_data,
        },
    )


@login_required
@require_POST
@rate_limit("matchup_vote", limit=30, period_seconds=60)
def matchup_vote_view(request, matchup_id: int):
    matchup = get_object_or_404(
        TournamentMatchup.objects.select_related("round", "round__tournament", "song_a", "song_b"),
        pk=matchup_id,
    )
    song_id = request.POST.get("song_id", "").strip()
    if not song_id.isdigit() or int(song_id) not in (matchup.song_a_id, matchup.song_b_id):
        return HttpResponseBadRequest("Canción inválida para esta llave.")

    if not matchup.round.is_voting_open:
        state = build_matchup_state(matchup, request.user)
        response = render(request, "engagement/partials/matchup_card.html", {"m": state})
        return _hx_toast(response, "La votación de esta ronda ya cerró.", "warning")

    _, created = TournamentVote.objects.get_or_create(
        matchup=matchup,
        user=request.user,
        defaults={"selected_song_id": int(song_id)},
    )
    if created:
        _award_participation_badge(request.user)

    state = build_matchup_state(matchup, request.user)
    if getattr(request, "htmx", False):
        response = render(request, "engagement/partials/matchup_card.html", {"m": state})
        msg = "¡Voto guardado en la llave!" if created else "Ya habías votado en esta llave."
        return _hx_toast(response, msg, "success" if created else "info")

    return redirect(matchup.round.tournament.get_absolute_url())


# ==============================================================================
# Trivias y Quizzes
# ==============================================================================
def quiz_list_view(request):
    quizzes = list(
        Quiz.objects.filter(is_active=True)
        .select_related("badge")
        .annotate(questions_count=Count("questions"))
    )
    best_scores = {}
    if request.user.is_authenticated:
        best_scores = dict(
            QuizAttempt.objects.filter(user=request.user)
            .values("quiz_id")
            .annotate(best=Max("score"))
            .values_list("quiz_id", "best")
        )
    return render(
        request,
        "engagement/quiz_list.html",
        {
            "quizzes": quizzes,
            "best_scores": best_scores,
        },
    )


def quiz_detail_view(request, slug: str):
    quiz = get_object_or_404(
        Quiz.objects.filter(is_active=True).select_related("badge").prefetch_related("questions__choices"),
        slug=slug,
    )
    questions = list(quiz.questions.all())
    previous_attempts = (
        QuizAttempt.objects.filter(quiz=quiz, user=request.user)[:5]
        if request.user.is_authenticated
        else []
    )
    return render(
        request,
        "engagement/quiz_detail.html",
        {
            "quiz": quiz,
            "questions": questions,
            "previous_attempts": previous_attempts,
        },
    )


@login_required
@require_POST
@rate_limit("quiz_submit", limit=15, period_seconds=60)
def quiz_submit_view(request, slug: str):
    quiz = get_object_or_404(
        Quiz.objects.filter(is_active=True).select_related("badge").prefetch_related("questions__choices"),
        slug=slug,
    )
    questions = list(quiz.questions.all())
    total_questions = len(questions)
    if total_questions == 0:
        return redirect(quiz.get_absolute_url())

    score = 0
    review_items = []
    for q in questions:
        chosen_id = request.POST.get(f"question_{q.id}", "").strip()
        chosen_choice = None
        correct_choice = None
        for ch in q.choices.all():
            if ch.is_correct:
                correct_choice = ch
            if chosen_id.isdigit() and ch.id == int(chosen_id):
                chosen_choice = ch
        is_right = bool(chosen_choice and chosen_choice.is_correct)
        if is_right:
            score += 1
        review_items.append(
            {
                "question": q,
                "chosen": chosen_choice,
                "correct": correct_choice,
                "is_right": is_right,
            }
        )

    # Award points only for improvement over previous best attempt (prevents farming)
    target_points = round((score / total_questions) * quiz.points_reward)
    prev_awarded_total = sum(
        QuizAttempt.objects.filter(quiz=quiz, user=request.user).values_list("points_awarded", flat=True)
    )
    points_to_award = max(0, target_points - prev_awarded_total)

    attempt = QuizAttempt.objects.create(
        quiz=quiz,
        user=request.user,
        score=score,
        total_questions=total_questions,
        points_awarded=points_to_award,
    )

    if points_to_award > 0:
        get_user_model().objects.filter(pk=request.user.pk).update(points=F("points") + points_to_award)
        request.user.refresh_from_db(fields=["points"])

    unlocked_badges = []
    passed = attempt.percentage >= 60
    if passed and quiz.badge:
        _, badge_created = UserBadge.objects.get_or_create(user=request.user, badge=quiz.badge)
        if badge_created:
            unlocked_badges.append(quiz.badge)

    if score > 0:
        _award_participation_badge(request.user)

    return render(
        request,
        "engagement/quiz_result.html",
        {
            "quiz": quiz,
            "attempt": attempt,
            "passed": passed,
            "review_items": review_items,
            "unlocked_badges": unlocked_badges,
        },
    )
