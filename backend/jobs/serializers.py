from rest_framework import serializers

from . import services
from .models import Application, Stage, StageChange


class StageChangeSerializer(serializers.ModelSerializer):
    class Meta:
        model = StageChange
        fields = ["from_stage", "to_stage", "changed_at"]


class ApplicationSerializer(serializers.ModelSerializer):
    stale = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            "id", "company", "position", "url", "location", "remote", "salary_min", "salary_max", "currency",
            "source", "stage", "position_in_stage", "applied_on", "next_action", "next_action_on", "notes",
            "created_at", "stage_changed_at", "stale",
        ]
        # Stage and order change only through /move/, so the history is always written.
        read_only_fields = ["position_in_stage", "created_at", "stage_changed_at"]

    def get_stale(self, obj) -> bool:
        return services.is_stale(obj)

    def validate(self, attrs):
        lo = attrs.get("salary_min", getattr(self.instance, "salary_min", None))
        hi = attrs.get("salary_max", getattr(self.instance, "salary_max", None))
        if lo is not None and hi is not None and hi < lo:
            raise serializers.ValidationError({"salary_max": "Must be at least the minimum."})
        if self.instance and "stage" in attrs and attrs["stage"] != self.instance.stage:
            raise serializers.ValidationError({"stage": "Use the move endpoint to change the stage."})
        return attrs

    def create(self, validated_data):
        return services.create_application(**validated_data)


class ApplicationDetailSerializer(ApplicationSerializer):
    changes = StageChangeSerializer(many=True, read_only=True)

    class Meta(ApplicationSerializer.Meta):
        fields = ApplicationSerializer.Meta.fields + ["changes"]


class MoveSerializer(serializers.Serializer):
    stage = serializers.ChoiceField(choices=Stage.choices)
    index = serializers.IntegerField(min_value=0, required=False)
