from django.urls import path

from . import views

app_name = "community"

urlpatterns = [
    path("comentarios/crear/", views.comment_create_view, name="comment_create"),
    path("comentarios/<int:pk>/reportar/", views.comment_report_view, name="comment_report"),
    path("comentarios/<int:pk>/eliminar/", views.comment_delete_view, name="comment_delete"),
    path("eventos/<slug:slug>/", views.live_event_detail_view, name="live_event_detail"),
    path("eventos/<slug:slug>/feed/", views.live_event_feed_view, name="live_event_feed"),
]
