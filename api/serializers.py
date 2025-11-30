from django.core.exceptions import ObjectDoesNotExist

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Department, School, Subject


class SchoolSerializer(serializers.ModelSerializer):
    departments_count = serializers.SerializerMethodField()

    class Meta:
        model = School
        fields = ["id", "name", "departments_count", "created_at"]

    @extend_schema_field(serializers.IntegerField)
    def get_departments_count(self, obj) -> int:
        # Use prefetch count if available, fallback to query
        if hasattr(obj, "departments_count_annotation"):
            return obj.departments_count_annotation
        return obj.departments.count()


class DepartmentSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source="school.name", read_only=True)
    subjects_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ["id", "name", "school_name", "subjects_count", "created_at"]

    @extend_schema_field(serializers.IntegerField)
    def get_subjects_count(self, obj) -> int:
        # Use prefetch count if available, fallback to query
        if hasattr(obj, "subjects_count_annotation"):
            return obj.subjects_count_annotation
        return obj.subjects.count()


class SubjectSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source="school.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Subject
        fields = [
            "id",
            "year",
            "exam_period",
            "title",
            "content",
            "conditions",
            "keywords",
            "school_name",
            "department_name",
            "is_ai_generated",
            "created_at",
        ]


# Custom serializers for nested structures
class ProblemSerializer(serializers.Serializer):
    number = serializers.IntegerField()
    type = serializers.CharField()
    content = serializers.CharField()
    conditions = serializers.ListField(child=serializers.CharField())


class GeneralInfoSerializer(serializers.Serializer):
    evaluation_criteria = serializers.ListField(
        child=serializers.CharField(), required=False, allow_empty=True
    )
    notes = serializers.ListField(
        child=serializers.CharField(), required=False, allow_empty=True
    )


class SubjectJSONSerializer(serializers.ModelSerializer):
    """JSON 구조를 그대로 반환하는 새로운 시리얼라이저"""

    school_name = serializers.CharField(source="school.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)

    # 구체적인 구조 정의
    problems = ProblemSerializer(many=True, read_only=True)
    general_info = GeneralInfoSerializer(read_only=True)
    keywords = serializers.ListField(child=serializers.CharField(), read_only=True)

    year = serializers.IntegerField(
        min_value=1900,
        max_value=3000,
        help_text="실기 문제가 출제된 연도 (3000 = AI 생성)",
    )

    class Meta:
        model = Subject
        fields = [
            "id",
            "year",
            "exam_period",
            "title",
            "context",
            "problems",
            "general_info",
            "keywords",
            "school_name",
            "department_name",
            "is_ai_generated",
            "created_at",
        ]


class TopicGenerationRequestSerializer(serializers.Serializer):
    school_id = serializers.IntegerField()
    department_id = serializers.IntegerField()
    keywords = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        allow_empty=True,
    )

    def validate(self, attrs):
        try:
            school = School.objects.get(id=attrs["school_id"])
            department = Department.objects.get(
                id=attrs["department_id"], school=school
            )
        except ObjectDoesNotExist:
            raise serializers.ValidationError(
                "Invalid school or department combination"
            )

        attrs["school"] = school
        attrs["department"] = department

        return attrs
