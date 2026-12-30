from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from apps.wiki.models import Member

from .models import BlogPost, Category, NewsArticle, PublicationStatus, Tag


def news_list_view(request):
    category_slug = request.GET.get("categoria", "").strip()
    member_slug = request.GET.get("integrante", "").strip()
    tag_slug = request.GET.get("tag", "").strip()

    queryset = (
        NewsArticle.objects.filter(status=PublicationStatus.PUBLISHED)
        .select_related("category", "author")
        .prefetch_related("tags", "related_members")
    )

    active_category = None
    active_member = None
    active_tag = None

    if category_slug:
        active_category = Category.objects.filter(slug=category_slug, kind=Category.Kind.NEWS).first()
        if active_category:
            queryset = queryset.filter(category=active_category)

    if member_slug:
        active_member = Member.objects.filter(slug=member_slug).first()
        if active_member:
            queryset = queryset.filter(related_members=active_member)

    if tag_slug:
        active_tag = Tag.objects.filter(slug=tag_slug).first()
        if active_tag:
            queryset = queryset.filter(tags=active_tag)

    paginator = Paginator(queryset, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    categories = Category.objects.filter(kind=Category.Kind.NEWS)
    members = Member.objects.all()

    return render(
        request,
        "editorial/news_list.html",
        {
            "page_obj": page_obj,
            "articles": page_obj.object_list,
            "categories": categories,
            "members": members,
            "active_category": active_category,
            "active_member": active_member,
            "active_tag": active_tag,
        },
    )


def news_detail_view(request, slug):
    qs = NewsArticle.objects.select_related("category", "author", "author__bias").prefetch_related(
        "tags", "related_members"
    )
    if not request.user.is_staff:
        qs = qs.filter(status=PublicationStatus.PUBLISHED)
    article = get_object_or_404(qs, slug=slug)

    related_news = (
        NewsArticle.objects.filter(status=PublicationStatus.PUBLISHED)
        .exclude(pk=article.pk)
        .select_related("category")[:3]
    )

    return render(
        request,
        "editorial/news_detail.html",
        {
            "article": article,
            "related_news": related_news,
        },
    )


def blog_list_view(request):
    category_slug = request.GET.get("categoria", "").strip()
    member_slug = request.GET.get("integrante", "").strip()
    tag_slug = request.GET.get("tag", "").strip()

    queryset = (
        BlogPost.objects.filter(status=PublicationStatus.PUBLISHED)
        .select_related("category", "author", "author__bias")
        .prefetch_related("tags", "related_members")
    )

    active_category = None
    active_member = None
    active_tag = None

    if category_slug:
        active_category = Category.objects.filter(slug=category_slug, kind=Category.Kind.BLOG).first()
        if active_category:
            queryset = queryset.filter(category=active_category)

    if member_slug:
        active_member = Member.objects.filter(slug=member_slug).first()
        if active_member:
            queryset = queryset.filter(related_members=active_member)

    if tag_slug:
        active_tag = Tag.objects.filter(slug=tag_slug).first()
        if active_tag:
            queryset = queryset.filter(tags=active_tag)

    paginator = Paginator(queryset, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    categories = Category.objects.filter(kind=Category.Kind.BLOG)
    members = Member.objects.all()

    return render(
        request,
        "editorial/blog_list.html",
        {
            "page_obj": page_obj,
            "posts": page_obj.object_list,
            "categories": categories,
            "members": members,
            "active_category": active_category,
            "active_member": active_member,
            "active_tag": active_tag,
        },
    )


def blog_detail_view(request, slug):
    qs = BlogPost.objects.select_related("category", "author", "author__bias").prefetch_related(
        "tags", "related_members"
    )
    if not request.user.is_staff:
        qs = qs.filter(status=PublicationStatus.PUBLISHED)
    post = get_object_or_404(qs, slug=slug)

    related_posts = (
        BlogPost.objects.filter(status=PublicationStatus.PUBLISHED)
        .exclude(pk=post.pk)
        .select_related("category", "author")[:3]
    )

    return render(
        request,
        "editorial/blog_detail.html",
        {
            "post": post,
            "related_posts": related_posts,
        },
    )
