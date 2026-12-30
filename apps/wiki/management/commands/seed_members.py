from datetime import date

from django.core.management.base import BaseCommand

from apps.wiki.models import Era, Member


INITIAL_MEMBERS = [
    {
        "slug": "jisoo",
        "stage_name": "JISOO",
        "full_name": "Kim Ji-soo",
        "role": "Vocalista · Visual",
        "birth_date": date(1995, 1, 3),
        "accent_color": "#9B5DE5",
        "bio": "Vocalista principal de timbre profundo, actriz y embajadora global. Conocida por su carisma sereno, sentido del humor y presencia escénica elegante.",
        "fun_facts": [
            "Debutó como solista en 2023 con el sencillo 'FLOWER' (ME).",
            "Es la integrante mayor de BLACKPINK y apasionada por los videojuegos.",
        ],
        "social_links": {
            "instagram": "https://www.instagram.com/sooyaaa__/",
            "youtube": "https://www.youtube.com/@sooyaaa__",
        },
        "order": 1,
    },
    {
        "slug": "jennie",
        "stage_name": "JENNIE",
        "full_name": "Kim Jennie",
        "role": "Rapera · Vocal",
        "birth_date": date(1996, 1, 16),
        "accent_color": "#F4A7BB",
        "bio": "Rapera principal, vocalista e ícono global de la moda. Fundadora de ODD ATELIER y primera integrante de BLACKPINK en debutar en solitario con 'SOLO'.",
        "fun_facts": [
            "Vivió varios años en Nueva Zelanda antes de volver a Corea del Sur.",
            "En 2018 lanzó 'SOLO', rompiendo récords para solistas femeninas de K-pop.",
        ],
        "social_links": {
            "instagram": "https://www.instagram.com/jennierubyjane/",
            "youtube": "https://www.youtube.com/@jennierubyjane",
        },
        "order": 2,
    },
    {
        "slug": "rose",
        "stage_name": "ROSÉ",
        "full_name": "Roseanne Park (Park Chae-young)",
        "role": "Vocalista Principal",
        "birth_date": date(1997, 2, 11),
        "accent_color": "#E2A0A0",
        "bio": "Vocalista principal y bailarina principal, reconocida por su voz única y emotiva, así como su destreza con la guitarra y el piano.",
        "fun_facts": [
            "Nació en Nueva Zelanda y creció en Melbourne, Australia.",
            "Su debut en solitario '-R-' incluyó los éxitos 'On The Ground' y 'Gone'.",
        ],
        "social_links": {
            "instagram": "https://www.instagram.com/roses_are_rosie/",
            "youtube": "https://www.youtube.com/@roses_are_rosie",
        },
        "order": 3,
    },
    {
        "slug": "lisa",
        "stage_name": "LISA",
        "full_name": "Lalisa Manobal",
        "role": "Bailarina · Rapera",
        "birth_date": date(1997, 3, 27),
        "accent_color": "#FACC15",
        "bio": "Bailarina principal, rapera principal y maknae de BLACKPINK. Fundadora de LLOUD y referente mundial del performance en escenario.",
        "fun_facts": [
            "Es originaria de Buriram, Tailandia, y domina varios idiomas.",
            "Su álbum sencillo 'LALISA' y el tema 'MONEY' acumularon récords globales.",
        ],
        "social_links": {
            "instagram": "https://www.instagram.com/lalalalisa_m/",
            "youtube": "https://www.youtube.com/@lalalalisa_m",
        },
        "order": 4,
    },
]

INITIAL_ERAS = [
    {
        "slug": "square-one-two",
        "name": "Square One / Square Two",
        "year_start": 2016,
        "year_end": 2017,
        "description": "La era del debut explosivo con 'BOOMBAYAH', 'WHISTLE', 'PLAYING WITH FIRE' y 'AS IF IT'S YOUR LAST'.",
        "accent_color": "#FF007F",
        "order": 1,
    },
    {
        "slug": "square-up",
        "name": "Square Up",
        "year_start": 2018,
        "year_end": 2018,
        "description": "El primer mini álbum y el fenómeno global de 'DDU-DU DDU-DU'.",
        "accent_color": "#F4A7BB",
        "order": 2,
    },
    {
        "slug": "kill-this-love",
        "name": "Kill This Love",
        "year_start": 2019,
        "year_end": 2019,
        "description": "Gira mundial In Your Area e histórica presentación en Coachella.",
        "accent_color": "#E11D48",
        "order": 3,
    },
    {
        "slug": "the-album",
        "name": "THE ALBUM",
        "year_start": 2020,
        "year_end": 2021,
        "description": "Primer álbum de estudio con 'How You Like That', 'Ice Cream' y 'Lovesick Girls'.",
        "accent_color": "#EC4899",
        "order": 4,
    },
    {
        "slug": "born-pink",
        "name": "BORN PINK",
        "year_start": 2022,
        "year_end": 2023,
        "description": "Segundo álbum de estudio ('Pink Venom', 'Shut Down') y la gira mundial récord BORN PINK.",
        "accent_color": "#F9A8D4",
        "order": 5,
    },
]


class Command(BaseCommand):
    help = "Siembra de forma idempotente las 4 integrantes y las eras principales de BLACKPINK."

    def handle(self, *args, **options):
        created_members = 0
        for data in INITIAL_MEMBERS:
            _, created = Member.objects.get_or_create(
                slug=data["slug"],
                defaults=data,
            )
            if created:
                created_members += 1

        created_eras = 0
        for data in INITIAL_ERAS:
            _, created = Era.objects.get_or_create(
                slug=data["slug"],
                defaults=data,
            )
            if created:
                created_eras += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed completado: {created_members} integrantes nuevas, {created_eras} eras nuevas."
            )
        )
