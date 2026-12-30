from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


# ==============================================================================
# 1. Encuestas Interactivas (HTMX)
# ==============================================================================
class Poll(models.Model):
    """Encuestas interactivas votables vía HTMX en Home y /comunidad/."""

    title = models.CharField("Pregunta / Título", max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    description = models.TextField("Descripción", blank=True)
    is_active = models.BooleanField("Activa", default=True, db_index=True)
    is_featured_home = models.BooleanField(
        "Destacada en el Home",
        default=False,
        help_text="Se mostrará en el widget 'Encuesta de la Semana' del Home.",
    )
    closes_at = models.DateTimeField("Fecha de cierre", null=True, blank=True)
    created_at = models.DateTimeField("Creada el", auto_now_add=True)

    class Meta:
        ordering = ["-is_featured_home", "-is_active", "-created_at"]
        verbose_name = "Encuesta"
        verbose_name_plural = "Encuestas"

    def __str__(self) -> str:
        return self.title

    @property
    def is_open(self) -> bool:
        if not self.is_active:
            return False
        if self.closes_at and timezone.now() > self.closes_at:
            return False
        return True


class PollOption(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="options", verbose_name="Encuesta")
    text = models.CharField("Opción", max_length=140)
    order = models.PositiveSmallIntegerField("Orden", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Opción de encuesta"
        verbose_name_plural = "Opciones de encuesta"

    def __str__(self) -> str:
        return f"{self.text} ({self.poll.title})"


class PollVote(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="votes", verbose_name="Encuesta")
    option = models.ForeignKey(PollOption, on_delete=models.CASCADE, related_name="votes", verbose_name="Opción")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="poll_votes",
        verbose_name="Usuario",
    )
    created_at = models.DateTimeField("Votado el", auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["poll", "user"], name="unique_poll_vote_per_user"),
        ]
        verbose_name = "Voto de encuesta"
        verbose_name_plural = "Votos de encuestas"

    def __str__(self) -> str:
        return f"{self.user} → {self.option.text}"


# ==============================================================================
# 2. Torneos Comunitarios de Canciones (Brackets por rondas globales)
# ==============================================================================
class Tournament(models.Model):
    """Torneos comunitarios de canciones (8 o 16 canciones) por rondas globales."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Borrador"
        ACTIVE = "active", "Activo"
        FINISHED = "finished", "Finalizado"

    class Size(models.IntegerChoices):
        EIGHT = 8, "8 canciones (Cuartos → Semifinal → Final)"
        SIXTEEN = 16, "16 canciones (Octavos → Cuartos → Semifinal → Final)"

    title = models.CharField("Título del torneo", max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField("Descripción", blank=True)
    size = models.PositiveSmallIntegerField("Tamaño", choices=Size.choices, default=Size.EIGHT)
    status = models.CharField(
        "Estado",
        max_length=12,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    champion_song = models.ForeignKey(
        "wiki.Song",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="won_tournaments",
        verbose_name="Canción ganadora",
    )
    created_at = models.DateTimeField("Creado el", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Torneo de Canciones"
        verbose_name_plural = "Torneos de Canciones"

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("engagement:tournament_detail", kwargs={"slug": self.slug})


class TournamentRound(models.Model):
    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name="rounds",
        verbose_name="Torneo",
    )
    round_number = models.PositiveSmallIntegerField("Número de ronda", default=1)
    name = models.CharField("Nombre de la ronda", max_length=80, help_text="Ej. Cuartos de Final, Semifinal, Final")
    starts_at = models.DateTimeField("Inicio de votación", null=True, blank=True)
    ends_at = models.DateTimeField("Cierre de votación", null=True, blank=True)
    is_closed = models.BooleanField("Ronda cerrada", default=False)

    class Meta:
        ordering = ["tournament", "round_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["tournament", "round_number"],
                name="unique_round_number_per_tournament",
            ),
        ]
        verbose_name = "Ronda de torneo"
        verbose_name_plural = "Rondas de torneo"

    def __str__(self) -> str:
        return f"{self.tournament.title} · R{self.round_number} ({self.name})"

    @property
    def is_voting_open(self) -> bool:
        if self.is_closed or self.tournament.status != Tournament.Status.ACTIVE:
            return False
        now = timezone.now()
        if self.starts_at and now < self.starts_at:
            return False
        if self.ends_at and now > self.ends_at:
            return False
        return True


class TournamentMatchup(models.Model):
    round = models.ForeignKey(
        TournamentRound,
        on_delete=models.CASCADE,
        related_name="matchups",
        verbose_name="Ronda",
    )
    match_order = models.PositiveSmallIntegerField("Orden de llave", default=1)
    song_a = models.ForeignKey(
        "wiki.Song",
        on_delete=models.CASCADE,
        related_name="matchups_as_a",
        verbose_name="Canción A",
    )
    song_b = models.ForeignKey(
        "wiki.Song",
        on_delete=models.CASCADE,
        related_name="matchups_as_b",
        verbose_name="Canción B",
    )
    winner = models.ForeignKey(
        "wiki.Song",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="won_matchups",
        verbose_name="Ganadora",
    )

    class Meta:
        ordering = ["round", "match_order"]
        verbose_name = "Llave 1 vs. 1"
        verbose_name_plural = "Llaves 1 vs. 1"

    def __str__(self) -> str:
        return f"{self.song_a.title} vs. {self.song_b.title}"


class TournamentVote(models.Model):
    matchup = models.ForeignKey(
        TournamentMatchup,
        on_delete=models.CASCADE,
        related_name="votes",
        verbose_name="Llave",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tournament_votes",
        verbose_name="Usuario",
    )
    selected_song = models.ForeignKey(
        "wiki.Song",
        on_delete=models.CASCADE,
        related_name="tournament_votes_received",
        verbose_name="Canción elegida",
    )
    created_at = models.DateTimeField("Votado el", auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["matchup", "user"],
                name="unique_tournament_vote_per_user",
            ),
        ]
        verbose_name = "Voto de torneo"
        verbose_name_plural = "Votos de torneos"

    def __str__(self) -> str:
        return f"{self.user} → {self.selected_song.title}"


# ==============================================================================
# 3. Trivias y Quizzes (con puntos y desbloqueo automático de Badges)
# ==============================================================================
class Quiz(models.Model):
    class Difficulty(models.TextChoices):
        EASY = "easy", "Fácil"
        MEDIUM = "medium", "Intermedio"
        HARD = "hard", "Experto BLINK"

    title = models.CharField("Título de la trivia", max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField("Descripción", blank=True)
    difficulty = models.CharField(
        "Dificultad",
        max_length=10,
        choices=Difficulty.choices,
        default=Difficulty.EASY,
    )
    points_reward = models.PositiveIntegerField(
        "Puntos máximos por completar",
        default=50,
        help_text="Se otorgan proporcionalmente al porcentaje de aciertos (sin duplicar puntos en reintentos).",
    )
    badge = models.ForeignKey(
        "accounts.Badge",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quizzes",
        verbose_name="Insignia desbloqueable",
        help_text="Se desbloquea automáticamente al aprobar con al menos 60% de aciertos.",
    )
    is_active = models.BooleanField("Activa", default=True, db_index=True)
    created_at = models.DateTimeField("Creada el", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Trivia / Quiz"
        verbose_name_plural = "Trivias y Quizzes"

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("engagement:quiz_detail", kwargs={"slug": self.slug})


class QuizQuestion(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions", verbose_name="Trivia")
    order = models.PositiveSmallIntegerField("Orden", default=1)
    prompt = models.TextField("Pregunta")
    explanation = models.TextField(
        "Explicación / Dato curioso",
        blank=True,
        help_text="Se muestra al finalizar la trivia para enriquecer el resultado.",
    )

    class Meta:
        ordering = ["quiz", "order", "id"]
        verbose_name = "Pregunta de trivia"
        verbose_name_plural = "Preguntas de trivia"

    def __str__(self) -> str:
        return f"#{self.order} {self.prompt[:60]}"


class QuizChoice(models.Model):
    question = models.ForeignKey(
        QuizQuestion,
        on_delete=models.CASCADE,
        related_name="choices",
        verbose_name="Pregunta",
    )
    text = models.CharField("Opción", max_length=220)
    is_correct = models.BooleanField("¿Es correcta?", default=False)

    class Meta:
        ordering = ["id"]
        verbose_name = "Opción de pregunta"
        verbose_name_plural = "Opciones de pregunta"

    def __str__(self) -> str:
        return self.text


class QuizAttempt(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts", verbose_name="Trivia")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quiz_attempts",
        verbose_name="Usuario",
    )
    score = models.PositiveSmallIntegerField("Aciertos")
    total_questions = models.PositiveSmallIntegerField("Total de preguntas")
    points_awarded = models.PositiveIntegerField("Puntos otorgados", default=0)
    completed_at = models.DateTimeField("Completada el", auto_now_add=True)

    class Meta:
        ordering = ["-completed_at"]
        verbose_name = "Intento de trivia"
        verbose_name_plural = "Intentos de trivias"

    def __str__(self) -> str:
        return f"{self.user} — {self.quiz.title} ({self.score}/{self.total_questions})"

    @property
    def percentage(self) -> int:
        if not self.total_questions:
            return 0
        return round((self.score / self.total_questions) * 100)
