from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import Badge
from apps.engagement.models import (
    Poll,
    PollOption,
    Quiz,
    QuizChoice,
    QuizQuestion,
    Tournament,
    TournamentMatchup,
    TournamentRound,
)
from apps.wiki.models import Song


class Command(BaseCommand):
    help = "Siembra de forma idempotente insignias, encuesta destacada, torneo inicial y trivia BLINK."

    def handle(self, *args, **options):
        # 1. Badges
        trivia_badge, _ = Badge.objects.get_or_create(
            slug="trivia-master-blink",
            defaults={
                "name": "Trivia Master BLINK",
                "description": "Aprobaste la Trivia Esencial BLINK con al menos 60% de aciertos.",
                "icon": "award",
                "color_hex": "#FF007F",
                "criteria_type": "quiz",
            },
        )
        Badge.objects.get_or_create(
            slug="blink-participante",
            defaults={
                "name": "BLINK Activo",
                "description": "Participaste votando en encuestas, torneos o trivias de la comunidad.",
                "icon": "sparkles",
                "color_hex": "#F4A7BB",
                "criteria_type": "engagement",
            },
        )

        # 2. Featured Poll for Home
        poll, poll_created = Poll.objects.get_or_create(
            slug="era-favorita-blackpink",
            defaults={
                "title": "¿Cuál es tu era musical favorita de BLACKPINK?",
                "description": "Vota por la era que mejor define tu historia como BLINK.",
                "is_active": True,
                "is_featured_home": True,
            },
        )
        if poll_created:
            for idx, text in enumerate(
                [
                    "Square One / Square Two (2016–2017)",
                    "Square Up / Kill This Love (2018–2019)",
                    "THE ALBUM (2020–2021)",
                    "BORN PINK (2022–2023)",
                ],
                start=1,
            ):
                PollOption.objects.create(poll=poll, text=text, order=idx)

        # 3. Initial Community Song Tournament (using seeded songs)
        tournament, t_created = Tournament.objects.get_or_create(
            slug="batalla-himnos-blackpink",
            defaults={
                "title": "Batalla de Himnos BLACKPINK",
                "description": "Vota en cada llave 1 vs. 1 para elegir el himno definitivo de la comunidad BLINK.",
                "size": Tournament.Size.EIGHT,
                "status": Tournament.Status.ACTIVE,
            },
        )
        if t_created:
            pair_slugs = [
                ("ddu-du-ddu-du", "kill-this-love"),
                ("how-you-like-that", "lovesick-girls"),
                ("pink-venom", "shut-down"),
                ("boombayah", "whistle"),
            ]
            songs_map = {s.slug: s for s in Song.objects.filter(slug__in=[x for p in pair_slugs for x in p])}
            valid_pairs = [(songs_map[a], songs_map[b]) for a, b in pair_slugs if a in songs_map and b in songs_map]
            if valid_pairs:
                now = timezone.now()
                rnd = TournamentRound.objects.create(
                    tournament=tournament,
                    round_number=1,
                    name="Cuartos de Final",
                    starts_at=now - timedelta(hours=1),
                    ends_at=now + timedelta(days=14),
                )
                for idx, (song_a, song_b) in enumerate(valid_pairs, start=1):
                    TournamentMatchup.objects.create(
                        round=rnd,
                        match_order=idx,
                        song_a=song_a,
                        song_b=song_b,
                    )

        # 4. Initial Quiz
        quiz, q_created = Quiz.objects.get_or_create(
            slug="trivia-esencial-blink",
            defaults={
                "title": "Trivia Esencial BLINK",
                "description": "Pon a prueba tu conocimiento sobre el debut, discografía e integrantes de BLACKPINK y desbloquea tu primera insignia.",
                "difficulty": Quiz.Difficulty.EASY,
                "points_reward": 100,
                "badge": trivia_badge,
                "is_active": True,
            },
        )
        if q_created:
            questions_spec = [
                (
                    1,
                    "¿En qué año debutó BLACKPINK oficialmente con 'SQUARE ONE'?",
                    "BLACKPINK debutó el 8 de agosto de 2016 con 'WHISTLE' y 'BOOMBAYAH'.",
                    [("2015", False), ("2016", True), ("2017", False), ("2018", False)],
                ),
                (
                    2,
                    "¿Qué integrante de BLACKPINK fue la primera en debutar como solista?",
                    "Jennie lanzó 'SOLO' en noviembre de 2018.",
                    [("Jisoo", False), ("Jennie", True), ("Rosé", False), ("Lisa", False)],
                ),
                (
                    3,
                    "¿Qué instrumento tradicional coreano abre el videoclip de 'Pink Venom'?",
                    "Jisoo interpreta el geomungo al inicio de 'Pink Venom'.",
                    [("Geomungo", True), ("Shamisen", False), ("Erhu", False), ("Koto", False)],
                ),
                (
                    4,
                    "¿Qué pieza de música clásica samplea 'Shut Down'?",
                    "'Shut Down' utiliza 'La Campanella' de Niccolò Paganini.",
                    [
                        ("Para Elisa de Beethoven", False),
                        ("La Campanella de Paganini", True),
                        ("Las Cuatro Estaciones de Vivaldi", False),
                        ("El Lago de los Cisnes", False),
                    ],
                ),
                (
                    5,
                    "¿Cuál fue el primer álbum de estudio completo de BLACKPINK?",
                    "'THE ALBUM' se estrenó el 2 de octubre de 2020.",
                    [("SQUARE UP", False), ("KILL THIS LOVE", False), ("THE ALBUM", True), ("BORN PINK", False)],
                ),
            ]
            for order, prompt, explanation, choices in questions_spec:
                q_obj = QuizQuestion.objects.create(
                    quiz=quiz,
                    order=order,
                    prompt=prompt,
                    explanation=explanation,
                )
                for text, is_correct in choices:
                    QuizChoice.objects.create(question=q_obj, text=text, is_correct=is_correct)

        self.stdout.write(
            self.style.SUCCESS(
                "Seed engagement completado (badges, encuesta destacada, torneo y trivia listos)."
            )
        )
