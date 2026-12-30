from django.urls import path

from . import views

app_name = "editorial"

urlpatterns = [
    path("noticias/", views.news_list_view, name="news_list"),
    path("noticias/<slug:slug>/", views.news_detail_view, name="news_detail"),
    path("blog/", views.blog_list_view, name="blog_list"),
    path("blog/<slug:slug>/", views.blog_detail_view, name="blog_detail"),
]
