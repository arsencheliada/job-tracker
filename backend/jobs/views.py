import csv

from django.http import HttpResponse
from rest_framework import viewsets
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from . import services
from .models import Application
from .serializers import ApplicationDetailSerializer, ApplicationSerializer, MoveSerializer


class ApplicationViewSet(viewsets.ModelViewSet):
    queryset = Application.objects.all()
    pagination_class = None  # a personal board: hundreds of cards at most
    filterset_fields = ["stage", "remote", "source"]
    search_fields = ["company", "position", "notes"]

    def get_serializer_class(self):
        return ApplicationDetailSerializer if self.action == "retrieve" else ApplicationSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.prefetch_related("changes") if self.action == "retrieve" else qs

    @action(detail=True, methods=["post"])
    def move(self, request, pk=None):
        s = MoveSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        app = services.move(self.get_object(), s.validated_data["stage"], s.validated_data.get("index"))
        return Response(ApplicationSerializer(app).data)

    @action(detail=False)
    def export(self, request):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="applications.csv"'
        writer = csv.writer(response)
        cols = ["company", "position", "stage", "applied_on", "location", "remote", "salary_min", "salary_max",
                "currency", "source", "url", "next_action", "next_action_on"]
        writer.writerow(cols)
        for app in Application.objects.order_by("company"):
            writer.writerow([getattr(app, c) if getattr(app, c) is not None else "" for c in cols])
        return response


@api_view(["GET"])
def stats_view(request):
    return Response(services.funnel())


@api_view(["GET"])
def upcoming_view(request):
    return Response(ApplicationSerializer(services.upcoming(), many=True).data)
