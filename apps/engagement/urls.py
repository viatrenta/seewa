from django.urls import path

from . import views

app_name = "engagement"

urlpatterns = [
    path("", views.community_hub_view, name="hub"),
    path("encuestas/", views.poll_list_view, name="poll_list"),
    path("encuestas/<slug:slug>/votar/", views.poll_vote_view, name="poll_vote"),
    path("torneos/", views.tournament_list_view, name="tournament_list"),
    path("torneos/<slug:slug>/", views.tournament_detail_view, name="tournament_detail"),
    path("torneos/llave/<int:matchup_id>/votar/", views.matchup_vote_view, name="matchup_vote"),
    path("trivias/", views.quiz_list_view, name="quiz_list"),
    path("trivias/<slug:slug>/", views.quiz_detail_view, name="quiz_detail"),
    path("trivias/<slug:slug>/enviar/", views.quiz_submit_view, name="quiz_submit"),
]
