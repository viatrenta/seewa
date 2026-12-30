from datetime import date

from django.core.management.base import BaseCommand

from apps.wiki.models import Album, Era, Member, Song

INITIAL_DISCOGRAPHY = [
    {
        "slug": "square-one",
        "title": "SQUARE ONE",
        "album_type": Album.AlbumType.SINGLE,
        "release_date": date(2016, 8, 8),
        "era_slug": "square-one-two",
        "description": "Álbum sencillo debut de BLACKPINK que presentó al mundo su identidad sonora dual: energía explosiva en 'BOOMBAYAH' y minimalismo hip-hop en 'WHISTLE'.",
        "songs": [
            {
                "slug": "whistle",
                "title": "WHISTLE",
                "track_number": 1,
                "duration_seconds": 211,
                "credits": "Producción: Teddy, Future Bounce · Letras: Teddy, Bekuh BOOM, B.I",
                "trivia": "Alcanzó un Perfect All-Kill (PAK) en los charts coreanos pocos días después del debut.",
                "youtube_url": "https://www.youtube.com/watch?v=dISNgvVpWlo",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
            {
                "slug": "boombayah",
                "title": "BOOMBAYAH",
                "track_number": 2,
                "duration_seconds": 240,
                "credits": "Producción: Teddy · Letras: Teddy, Bekuh BOOM",
                "trivia": "Fue el primer MV debut de un grupo de K-pop en superar los 1,000 millones de vistas en YouTube.",
                "youtube_url": "https://www.youtube.com/watch?v=bwmSjveL3Lc",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
        ],
    },
    {
        "slug": "square-up",
        "title": "SQUARE UP",
        "album_type": Album.AlbumType.MINI,
        "release_date": date(2018, 6, 15),
        "era_slug": "square-up",
        "description": "Primer mini álbum de BLACKPINK, marcado por el himno global 'DDU-DU DDU-DU' y un sonido más audaz y confiado.",
        "songs": [
            {
                "slug": "ddu-du-ddu-du",
                "title": "DDU-DU DDU-DU",
                "track_number": 1,
                "duration_seconds": 209,
                "credits": "Producción: Teddy, 24, R.Tee, Bekuh BOOM",
                "trivia": "Primer videoclip de un grupo de K-pop en superar los 2,000 millones de reproducciones en YouTube.",
                "youtube_url": "https://www.youtube.com/watch?v=IHNzOHi8sJs",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
            {
                "slug": "forever-young",
                "title": "Forever Young",
                "track_number": 2,
                "duration_seconds": 237,
                "credits": "Producción: Teddy, Future Bounce, R.Tee",
                "trivia": "Grabada originalmente antes del debut y muy querida por los BLINKs como cierre de conciertos.",
                "youtube_url": "",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
        ],
    },
    {
        "slug": "kill-this-love",
        "title": "KILL THIS LOVE",
        "album_type": Album.AlbumType.MINI,
        "release_date": date(2019, 4, 5),
        "era_slug": "kill-this-love",
        "description": "Segundo mini álbum con arreglos de metales épicos que acompañó la histórica presentación de BLACKPINK en Coachella 2019.",
        "songs": [
            {
                "slug": "kill-this-love",
                "title": "Kill This Love",
                "track_number": 1,
                "duration_seconds": 189,
                "credits": "Producción: Teddy, R.Tee, 24, Bekuh BOOM",
                "trivia": "Incluye trompetas y tambores de marcha que definen la estética militar-pop del videoclip.",
                "youtube_url": "https://www.youtube.com/watch?v=2S24-y0Ij3Y",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
            {
                "slug": "dont-know-what-to-do",
                "title": "Don't Know What To Do",
                "track_number": 2,
                "duration_seconds": 201,
                "credits": "Producción: Teddy, 24, Brian Lee, Bekuh BOOM",
                "trivia": "Su coreografía fluida fue uno de los momentos más celebrados de la gira In Your Area.",
                "youtube_url": "",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
        ],
    },
    {
        "slug": "the-album",
        "title": "THE ALBUM",
        "album_type": Album.AlbumType.STUDIO,
        "release_date": date(2020, 10, 2),
        "era_slug": "the-album",
        "description": "Primer álbum de estudio de BLACKPINK, combinando pop, hip-hop, R&B y colaboraciones internacionales con Selena Gomez y Cardi B.",
        "songs": [
            {
                "slug": "how-you-like-that",
                "title": "How You Like That",
                "track_number": 1,
                "duration_seconds": 181,
                "credits": "Producción: Teddy, R.Tee, 24 · Letras: Teddy, Danny Chung",
                "trivia": "Rompió múltiples récords Guinness en su estreno y popularizó el hanbok moderno a nivel mundial.",
                "youtube_url": "https://www.youtube.com/watch?v=ioNng23DkIM",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
            {
                "slug": "lovesick-girls",
                "title": "Lovesick Girls",
                "track_number": 5,
                "duration_seconds": 192,
                "credits": "Producción: Teddy, 24, David Guetta, R.Tee · Letras: Teddy, LØREN, Jisoo, Jennie",
                "trivia": "Jisoo y Jennie participaron en la escritura de la letra, y Jennie también co-compuso la melodía.",
                "youtube_url": "https://www.youtube.com/watch?v=dyRsYk0LyA8",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
        ],
    },
    {
        "slug": "born-pink",
        "title": "BORN PINK",
        "album_type": Album.AlbumType.STUDIO,
        "release_date": date(2022, 9, 16),
        "era_slug": "born-pink",
        "description": "Segundo álbum de estudio que debutó #1 en Billboard 200 y dio origen a la gira mundial más taquillera de un grupo femenino.",
        "songs": [
            {
                "slug": "pink-venom",
                "title": "Pink Venom",
                "track_number": 1,
                "duration_seconds": 186,
                "credits": "Producción: Teddy, 24, R.Tee, IDO",
                "trivia": "Abre con el sonido tradicional coreano del geomungo interpretado por Jisoo en el MV.",
                "youtube_url": "https://www.youtube.com/watch?v=gQlMMD8auMs",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
            {
                "slug": "shut-down",
                "title": "Shut Down",
                "track_number": 2,
                "duration_seconds": 175,
                "credits": "Producción: Teddy, 24 · Sample: 'La Campanella' de Niccolò Paganini",
                "trivia": "El videoclip rinde homenaje directo a escenas icónicas de MVs anteriores como BOOMBAYAH y DDU-DU DDU-DU.",
                "youtube_url": "https://www.youtube.com/watch?v=POe9SOEKotk",
                "members": ["jisoo", "jennie", "rose", "lisa"],
            },
        ],
    },
]


class Command(BaseCommand):
    help = "Siembra de forma idempotente la discografía principal (álbumes y canciones) de BLACKPINK."

    def handle(self, *args, **options):
        members_by_slug = {m.slug: m for m in Member.objects.all()}
        eras_by_slug = {e.slug: e for e in Era.objects.all()}

        created_albums = 0
        created_songs = 0

        for album_data in INITIAL_DISCOGRAPHY:
            songs_list = album_data["songs"]
            era = eras_by_slug.get(album_data["era_slug"])
            album, album_created = Album.objects.get_or_create(
                slug=album_data["slug"],
                defaults={
                    "title": album_data["title"],
                    "album_type": album_data["album_type"],
                    "release_date": album_data["release_date"],
                    "era": era,
                    "description": album_data["description"],
                },
            )
            if album_created:
                created_albums += 1

            for song_data in songs_list:
                song, song_created = Song.objects.get_or_create(
                    slug=song_data["slug"],
                    defaults={
                        "title": song_data["title"],
                        "album": album,
                        "track_number": song_data["track_number"],
                        "duration_seconds": song_data["duration_seconds"],
                        "credits": song_data["credits"],
                        "trivia": song_data["trivia"],
                        "youtube_url": song_data["youtube_url"],
                    },
                )
                if song_created:
                    created_songs += 1
                    linked_members = [
                        members_by_slug[s] for s in song_data["members"] if s in members_by_slug
                    ]
                    if linked_members:
                        song.members.set(linked_members)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed discografía completado: {created_albums} álbumes nuevos, {created_songs} canciones nuevas."
            )
        )
