from django.contrib import admin
from django.db.models import Count
from unfold.admin import ModelAdmin, TabularInline

from .models import (
    Poll,
    PollOption,
    PollVote,
    Quiz,
    QuizAttempt,
    QuizChoice,
    QuizQuestion,
    Tournament,
    TournamentMatchup,
    TournamentRound,
    TournamentVote,
)


class PollOptionInline(TabularInline):
    model = PollOption
    extra = 2
    fields = ("order", "text")


@admin.register(Poll)
class PollAdmin(ModelAdmin):
    list_display = ("title", "is_active", "is_featured_home", "closes_at", "votes_count", "created_at")
    list_filter = ("is_active", "is_featured_home")
    list_editable = ("is_active", "is_featured_home")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "description")
    inlines = [PollOptionInline]

    @admin.display(description="Votos")
    def votes_count(self, obj):
        return obj.votes.count()


@admin.register(PollVote)
class PollVoteAdmin(ModelAdmin):
    list_display = ("poll", "option", "user", "created_at")
    list_filter = ("poll",)
    readonly_fields = ("poll", "option", "user", "created_at")


class TournamentRoundInline(TabularInline):
    model = TournamentRound
    extra = 0
    fields = ("round_number", "name", "starts_at", "ends_at", "is_closed")


@admin.register(Tournament)
class TournamentAdmin(ModelAdmin):
    list_display = ("title", "size", "status", "champion_song", "created_at")
    list_filter = ("status", "size")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "description")
    inlines = [TournamentRoundInline]


class TournamentMatchupInline(TabularInline):
    model = TournamentMatchup
    extra = 1
    fields = ("match_order", "song_a", "song_b", "winner")


@admin.register(TournamentRound)
class TournamentRoundAdmin(ModelAdmin):
    list_display = ("tournament", "round_number", "name", "starts_at", "ends_at", "is_closed")
    list_filter = ("tournament", "is_closed")
    inlines = [TournamentMatchupInline]
    actions = ("close_and_advance_round",)

    @admin.action(description="Cerrar ronda y avanzar ganadoras a la siguiente ronda")
    def close_and_advance_round(self, request, queryset):
        advanced = 0
        for rnd in queryset.select_related("tournament"):
            matchups = list(rnd.matchups.select_related("song_a", "song_b").order_by("match_order"))
            if not matchups:
                continue
            winners = []
            for m in matchups:
                if not m.winner_id:
                    counts = dict(
                        m.votes.values("selected_song_id")
                        .annotate(total=Count("id"))
                        .values_list("selected_song_id", "total")
                    )
                    votes_a = counts.get(m.song_a_id, 0)
                    votes_b = counts.get(m.song_b_id, 0)
                    m.winner = m.song_a if votes_a >= votes_b else m.song_b
                    m.save(update_fields=["winner"])
                winners.append(m.winner)

            rnd.is_closed = True
            rnd.save(update_fields=["is_closed"])

            if len(winners) == 1:
                rnd.tournament.champion_song = winners[0]
                rnd.tournament.status = Tournament.Status.FINISHED
                rnd.tournament.save(update_fields=["champion_song", "status"])
            elif len(winners) >= 2:
                next_num = rnd.round_number + 1
                next_name = "Final" if len(winners) == 2 else ("Semifinal" if len(winners) == 4 else f"Ronda {next_num}")
                next_round, created = TournamentRound.objects.get_or_create(
                    tournament=rnd.tournament,
                    round_number=next_num,
                    defaults={"name": next_name},
                )
                if created:
                    for idx in range(0, len(winners) - 1, 2):
                        TournamentMatchup.objects.create(
                            round=next_round,
                            match_order=(idx // 2) + 1,
                            song_a=winners[idx],
                            song_b=winners[idx + 1],
                        )
            advanced += 1
        self.message_user(request, f"{advanced} ronda(s) cerrada(s) y avanzada(s).")


@admin.register(TournamentVote)
class TournamentVoteAdmin(ModelAdmin):
    list_display = ("matchup", "user", "selected_song", "created_at")
    readonly_fields = ("matchup", "user", "selected_song", "created_at")


class QuizChoiceInline(TabularInline):
    model = QuizChoice
    extra = 4
    fields = ("text", "is_correct")


@admin.register(QuizQuestion)
class QuizQuestionAdmin(ModelAdmin):
    list_display = ("quiz", "order", "prompt")
    list_filter = ("quiz",)
    inlines = [QuizChoiceInline]


@admin.register(Quiz)
class QuizAdmin(ModelAdmin):
    list_display = ("title", "difficulty", "points_reward", "badge", "is_active", "questions_count")
    list_filter = ("is_active", "difficulty")
    list_editable = ("is_active",)
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "description")

    @admin.display(description="Preguntas")
    def questions_count(self, obj):
        return obj.questions.count()


@admin.register(QuizAttempt)
class QuizAttemptAdmin(ModelAdmin):
    list_display = ("quiz", "user", "score", "total_questions", "points_awarded", "completed_at")
    list_filter = ("quiz",)
    readonly_fields = ("quiz", "user", "score", "total_questions", "points_awarded", "completed_at")
