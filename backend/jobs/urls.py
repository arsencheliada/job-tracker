from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("applications", views.ApplicationViewSet)

urlpatterns = [
    path("stats/", views.stats_view),
    path("upcoming/", views.upcoming_view),
    path("", include(router.urls)),
]
