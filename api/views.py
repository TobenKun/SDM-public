import hashlib
import json
import logging

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Count
from django.utils.decorators import method_decorator
from django.utils.timezone import now

from anthropic import APIError, RateLimitError
from django_ratelimit.decorators import ratelimit
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    extend_schema,
)
from rest_framework import generics, status
from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response

from ai_generator.generator import TopicGeneratorService
from config.constants import TOPIC_GENERATION_ERROR

from .mixins import QuerySetFilterMixin
from .models import Department, School, Subject
from .serializers import (
    DepartmentSerializer,
    SchoolSerializer,
    SubjectJSONSerializer,
    TopicGenerationRequestSerializer,
)

logger = logging.getLogger(__name__)


def get_session_based_key(group, request):
    """
    개선된 세션 기반 rate limiting 키 함수

    미들웨어에서 세션이 이미 생성되었으므로
    세션 키를 직접 사용하거나 IP로 fallback
    """
    try:
        # 세션이 있고 세션 키가 있으면 사용
        if hasattr(request, "session") and request.session.session_key:
            return f"session:{request.session.session_key}"
    except Exception as e:
        logger.warning(f"Failed to access session for rate limiting: {e}")

    # Fallback: IP 기반 (프록시 환경 고려)
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
        return f"ip:{ip}"

    return f"ip:{request.META.get('REMOTE_ADDR', 'unknown')}"


@extend_schema(
    tags=["Schools"],
    summary="학교 목록 조회",
    description="등록된 모든 학교 목록을 조회합니다.",
    responses={200: SchoolSerializer(many=True)},
)
class SchoolListView(generics.ListAPIView):
    """List all schools"""

    queryset = School.objects.prefetch_related("departments").annotate(
        departments_count_annotation=Count("departments")
    )  # type: ignore
    serializer_class = SchoolSerializer


@extend_schema(
    tags=["Schools"],
    summary="학과 목록 조회",
    description="특정 학교의 학과 목록을 조회합니다.",
    responses={200: DepartmentSerializer(many=True)},
)
class SchoolDepartmentListView(generics.ListAPIView):
    """List departments for a specific school"""

    serializer_class = DepartmentSerializer

    def get_queryset(self):  # type: ignore
        school_id = self.kwargs["school_id"]
        return (
            Department.objects.filter(school_id=school_id)
            .select_related("school")
            .prefetch_related("subjects")
            .annotate(subjects_count_annotation=Count("subjects"))
        )  # type: ignore


@extend_schema(
    tags=["Subjects"],
    summary="문제 목록 조회",
    description="실기 문제 목록을 조회합니다. 학교, 학과, 연도, 시험 기간, AI 생성 여부로 필터링 가능합니다.",
    parameters=[
        OpenApiParameter(
            name="school_id",
            type=OpenApiTypes.INT,
            location=OpenApiParameter.QUERY,
            description="학교 ID로 필터링",
            required=False,
        ),
        OpenApiParameter(
            name="department_id",
            type=OpenApiTypes.INT,
            location=OpenApiParameter.QUERY,
            description="학과 ID로 필터링",
            required=False,
        ),
        OpenApiParameter(
            name="year",
            type=OpenApiTypes.INT,
            location=OpenApiParameter.QUERY,
            description="연도로 필터링",
            required=False,
        ),
        OpenApiParameter(
            name="exam_period",
            type=OpenApiTypes.STR,
            location=OpenApiParameter.QUERY,
            description='시험 기간으로 필터링 (예: "정시", "수시")',
            required=False,
        ),
        OpenApiParameter(
            name="is_ai_generated",
            type=OpenApiTypes.BOOL,
            location=OpenApiParameter.QUERY,
            description="AI 생성 여부로 필터링 (true: AI 생성 문제만, false: 실제 기출문제만)",
            required=False,
        ),
    ],
    responses={200: SubjectJSONSerializer(many=True)},
)
@method_decorator(
    ratelimit(key=get_session_based_key, rate="100/hour", method="GET", block=True),
    name="get",
)
class SubjectListView(QuerySetFilterMixin, generics.ListAPIView):
    """List subjects with optional filtering"""

    queryset = Subject.objects.select_related("school", "department")
    serializer_class = SubjectJSONSerializer

    def get_queryset(self):
        """Apply filters and return optimized queryset"""
        # Get base queryset and ensure it's a QuerySet
        base_queryset = super().get_queryset()
        filter_params = self.get_filter_params(self.request)
        filtered_queryset = self.apply_filters(base_queryset, filter_params)
        return filtered_queryset.order_by("-year", "-created_at")


@extend_schema(
    tags=["Subjects"],
    summary="문제 상세 조회",
    description="특정 실기 문제의 상세 정보를 조회합니다.",
    responses={
        200: SubjectJSONSerializer,
        404: {"description": "Subject not found"},
    },
)
@method_decorator(
    ratelimit(key=get_session_based_key, rate="50/hour", method="GET", block=True),
    name="get",
)
class SubjectDetailView(generics.RetrieveAPIView):
    """Get a specific subject by ID"""

    queryset = Subject.objects.select_related("school", "department")  # type: ignore
    serializer_class = SubjectJSONSerializer


@extend_schema(
    tags=["AI Generation"],
    summary="AI 주제 생성",
    description="AI를 활용하여 새로운 실기 주제를 생성합니다. 세션당 시간당 5회로 제한됩니다.",
    request=TopicGenerationRequestSerializer,
    responses={
        201: SubjectJSONSerializer,
        400: {"description": "Bad Request - Validation Error"},
        429: {"description": "Too Many Requests - Rate Limit Exceeded"},
        502: {"description": "Bad Gateway - AI Response Processing Error"},
        503: {"description": "Service Unavailable - AI Service Error"},
        500: {"description": "Internal Server Error"},
    },
    examples=[
        OpenApiExample(
            "Request Example",
            summary="주제 생성 요청 예시",
            description="서울대학교 디자인과 주제 생성 요청",
            value={
                "school_id": 1,
                "department_id": 1,
                "keywords": ["변화", "입체표현"],
            },
            request_only=True,
        ),
        OpenApiExample(
            "Validation Error",
            summary="요청 데이터 검증 오류",
            description="필수 필드 누락 또는 잘못된 데이터 형식",
            value={
                "school_id": ["This field is required."],
                "department_id": ["This field is required."],
            },
            status_codes=[400],
            response_only=True,
        ),
        OpenApiExample(
            "Rate Limit (Session)",
            summary="세션 기반 요청 한도 초과",
            description="시간당 5회 제한 초과시 응답 (정확한 대기시간 포함)",
            value={
                "error": "요청 한도를 초과했습니다. 잠시 후 다시 시도해 주세요.",
                "message": "Rate limit exceeded. Please try again later.",
                "retry_after": 1339,
            },
            status_codes=[429],
            response_only=True,
        ),
        OpenApiExample(
            "Rate Limit (API)",
            summary="AI API 요청 한도 초과",
            description="Anthropic API 호출 한도 초과시 응답",
            value={"error": "API 요청 한도를 초과했습니다. 잠시 후 다시 시도해주세요."},
            status_codes=[429],
            response_only=True,
        ),
        OpenApiExample(
            "AI Response Parse Error",
            summary="AI 응답 파싱 오류",
            description="AI 서비스 응답을 처리할 수 없는 경우",
            value={"error": "AI 응답 처리 중 오류가 발생했습니다. 다시 시도해주세요."},
            status_codes=[502],
            response_only=True,
        ),
        OpenApiExample(
            "AI Service Error",
            summary="AI 서비스 오류",
            description="Anthropic API 서비스 장애시 응답",
            value={
                "error": "AI 서비스에 일시적인 문제가 발생했습니다. 잠시 후 다시 시도해주세요."
            },
            status_codes=[503],
            response_only=True,
        ),
        OpenApiExample(
            "Internal Server Error",
            summary="서버 내부 오류",
            description="예상치 못한 서버 오류 발생시 응답",
            value={
                "error": "서버에 일시적인 문제가 발생했습니다. 관리자에게 문의해주세요."
            },
            status_codes=[500],
            response_only=True,
        ),
    ],
)
@ratelimit(key=get_session_based_key, rate="5/hour", method="POST", block=False)
@api_view(["POST"])
def generate_topic(request: Request) -> Response:
    """Generate a new topic using AI"""

    # Check rate limiting
    if getattr(request, "limited", False):
        reset_time = 3600 - (now().minute * 60 + now().second)
        return Response(
            {
                "error": "요청 한도를 초과했습니다. 잠시 후 다시 시도해 주세요.",
                "message": "Rate limit exceeded. Please try again later.",
                "retry_after": reset_time,  # 1 hour in seconds
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    serializer = TopicGenerationRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    validated_data = serializer.validated_data
    school: School = validated_data["school"]  # type: ignore
    department: Department = validated_data["department"]  # type: ignore
    keywords: list[str] = validated_data.get("keywords", [])  # type: ignore

    try:
        # Get reference subjects for context - prioritize real exam problems
        real_subjects = (
            Subject.objects.filter(
                school=school, department=department, is_ai_generated=False
            )
            .select_related("school", "department")
            .order_by("-year", "-created_at")[:5]
        )

        # If we have fewer than 5 real subjects, supplement with AI-generated ones
        real_count = real_subjects.count()
        if real_count < 5:
            ai_subjects = (
                Subject.objects.filter(
                    school=school, department=department, is_ai_generated=True
                )
                .select_related("school", "department")
                .order_by("-created_at")[: (5 - real_count)]
            )
            # Combine real and AI subjects (real subjects first)
            reference_subjects = list(real_subjects) + list(ai_subjects)
        else:
            reference_subjects = real_subjects

        reference_data = []
        for subject in reference_subjects:
            reference_data.append(
                {
                    "title": subject.title,
                    "content": subject.content,
                    "conditions": subject.conditions,
                    "keywords": subject.keywords,
                    "year": subject.year,
                    "exam_period": subject.exam_period,
                    "context": subject.context,
                    "problems": subject.problems,
                    "general_info": subject.general_info,
                }
            )

        # Generate new topic using AI
        generator = TopicGeneratorService()
        generated_data = generator.generate_topic(
            school_name=str(school.name),
            department_name=str(department.name),
            keywords=keywords,
            reference_subjects=reference_data,
        )

        # Create new subject
        new_subject = Subject.objects.create(  # type: ignore
            school=school,
            department=department,
            year=3000,  # AI 생성 문제는 3000년으로 고정
            exam_period=generated_data.get("exam_period", "정시"),
            title=generated_data["title"],
            context=generated_data.get("context"),
            problems=generated_data.get("problems", []),
            general_info=generated_data.get("general_info", {}),
            keywords=generated_data.get("keywords", keywords),
            is_ai_generated=True,  # AI 생성 문제로 마킹
        )

        # Return the created subject
        response_serializer = SubjectJSONSerializer(new_subject)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)

    except RateLimitError as e:
        logger.error(f"API rate limit exceeded: {str(e)}")
        return Response(
            {"error": "API 요청 한도를 초과했습니다. 잠시 후 다시 시도해주세요."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    except APIError as e:
        logger.error(f"Anthropic API error: {str(e)}")
        return Response(
            {
                "error": "AI 서비스에 일시적인 문제가 발생했습니다. 잠시 후 다시 시도해주세요."
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse AI response: {str(e)}")
        return Response(
            {"error": "AI 응답 처리 중 오류가 발생했습니다. 다시 시도해주세요."},
            status=status.HTTP_502_BAD_GATEWAY,
        )
    except ValidationError as e:
        logger.error(f"Data validation error: {str(e)}")
        return Response(
            {"error": "입력 데이터에 오류가 있습니다."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except IntegrityError as e:
        logger.error(f"Database integrity error: {str(e)}")
        return Response(
            {"error": "데이터 저장 중 오류가 발생했습니다."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    except ValueError as e:
        logger.error(f"Value error: {str(e)}")
        return Response(
            {"error": "처리할 수 없는 데이터 형식입니다."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as e:
        logger.error(f"Error generating topic: {str(e)}")
        return Response(
            {"error": TOPIC_GENERATION_ERROR},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@extend_schema(
    tags=["AI Generation"],
    summary="AI 주제 생성 (Mock)",
    description=(
        "테스트용 Mock AI 주제 생성 엔드포인트입니다. "
        "실제 AI 호출 없이 미리 정해진 응답을 반환합니다. "
        "Rate limit 테스트용으로 실제 API와 동일한 제한(시간당 5회)이 적용됩니다."
    ),
    request=TopicGenerationRequestSerializer,
    responses={
        200: {
            "description": "Mock topic generated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "title": "종이컵을 활용한 '변화와 소통' 표현",
                        "content": "주어진 종이컵을 활용하여 변화와 소통이라는 주제를 시각적으로 표현하세요.",
                        "conditions": (
                            "- 시험 시간: 5시간\\n"
                            "- 재료: 연필(4B-6B), 색연필 2색 선택\\n"
                            "- 종이컵 외 추가 요소 그리기 금지"
                        ),
                        "keywords": ["변화", "소통", "종이컵", "입체표현"],
                        "school_name": "테스트 대학교",
                        "department_name": "테스트과",
                        "is_ai_generated": False,
                        "mock_response": True,
                    }
                }
            },
        },
        400: {"description": "Bad Request - Validation Error"},
        429: {"description": "Too Many Requests - Rate Limit Exceeded"},
    },
)
@ratelimit(key=get_session_based_key, rate="5/hour", method="POST", block=False)
@api_view(["POST"])
def generate_topic_mock(request: Request) -> Response:
    """Generate a mock topic for testing purposes (no AI call, no DB save)"""

    # Check rate limiting (same as real API)
    if getattr(request, "limited", False):
        reset_time = 3600 - (now().minute * 60 + now().second)
        return Response(
            {
                "error": "요청 한도를 초과했습니다. 잠시 후 다시 시도해 주세요.",
                "message": "Rate limit exceeded. Please try again later.",
                "retry_after": reset_time,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    serializer = TopicGenerationRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    validated_data = serializer.validated_data
    school: School = validated_data["school"]  # type: ignore
    department: Department = validated_data["department"]  # type: ignore
    keywords: list[str] = validated_data.get("keywords", [])  # type: ignore

    # Mock response templates with real API structure
    mock_templates = [
        {
            "title": "종이컵을 활용한 '{keyword}' 표현",
            "context": (
                "일상 사물을 활용한 창의적 표현 능력을 평가하는 문제입니다. "
                "종이컵의 특성을 이해하고 주어진 주제를 시각적으로 해석하여 작품을 완성하시오."
            ),
            "problems": [
                {
                    "number": 1,
                    "type": "연필소묘",
                    "content": "종이컵 3개를 다양한 각도로 배치하고 관찰하여 그리시오.",
                    "conditions": [
                        "답안지는 세로로 작성할 것",
                        "종이컵의 재질감을 섬세하게 표현할 것",
                        "빛의 방향을 일정하게 유지할 것",
                        "배경은 최소한으로 표현할 것",
                    ],
                },
                {
                    "number": 2,
                    "type": "채색화",
                    "content": "종이컵을 활용하여 '{keyword}'를 주제로 한 창의적 작품을 완성하시오.",
                    "conditions": [
                        "답안지는 가로로 작성할 것",
                        "종이컵의 형태 변형 가능",
                        "색채 조화를 고려할 것",
                        "주제 해석의 독창성을 보일 것",
                    ],
                },
            ],
            "general_info": {
                "evaluation_criteria": [
                    "관찰력과 표현력",
                    "창의적 해석 능력",
                    "색채 감각",
                    "화면 구성력",
                    "기법의 숙련도",
                ],
                "notes": [
                    "시험 시간은 각 문제당 2시간 30분씩 총 5시간",
                    "준비물은 연필, 지우개, 색연필, 수채화 도구 일체",
                    "화지는 학교에서 제공",
                    "수험번호는 검정 볼펜으로만 기재",
                ],
            },
            "base_keywords": ["종이컵", "입체표현", "구조", "관찰"],
        },
        {
            "title": "빛과 그림자로 표현하는 '{keyword}'",
            "context": (
                "빛과 그림자의 관계를 통해 주제를 표현하는 능력을 평가하는 문제입니다. "
                "명암 대비를 효과적으로 활용하여 작품을 완성하시오."
            ),
            "problems": [
                {
                    "number": 1,
                    "type": "연필소묘",
                    "content": "단일 광원 아래 놓인 기하도형들의 명암 변화를 관찰하여 그리시오.",
                    "conditions": [
                        "답안지는 세로로 작성할 것",
                        "최소 3개 이상의 기하도형을 배치할 것",
                        "투영된 그림자도 함께 표현할 것",
                        "명암의 단계적 변화를 세밀하게 표현할 것",
                    ],
                },
                {
                    "number": 2,
                    "type": "수채화",
                    "content": "빛과 그림자의 대비를 활용하여 '{keyword}'를 주제로 한 작품을 완성하시오.",
                    "conditions": [
                        "답안지는 가로로 작성할 것",
                        "수채화 기법을 적극 활용할 것",
                        "명암 대비에 중점을 둘 것",
                        "색채의 명도 변화를 효과적으로 사용할 것",
                    ],
                },
            ],
            "general_info": {
                "evaluation_criteria": [
                    "명암 표현 능력",
                    "수채화 기법의 이해도",
                    "창의적 해석",
                    "화면 구성력",
                    "주제 전달력",
                ],
                "notes": [
                    "시험 시간은 각 문제당 2시간씩 총 4시간",
                    "준비물은 연필, 수채화 도구, 붓 일체",
                    "화지는 학교에서 제공",
                    "물통과 팔레트는 개인 지참",
                ],
            },
            "base_keywords": ["빛", "그림자", "명암", "대비", "수채화"],
        },
        {
            "title": "기하학적 형태를 통한 '{keyword}' 해석",
            "context": (
                "추상적 사고력과 조형 능력을 평가하는 문제입니다. "
                "기하학적 요소를 활용하여 주제를 창의적으로 해석하고 표현하시오."
            ),
            "problems": [
                {
                    "number": 1,
                    "type": "연필소묘",
                    "content": "다양한 기하학적 형태들의 조합을 통해 균형감 있는 구성을 완성하시오.",
                    "conditions": [
                        "답안지는 세로로 작성할 것",
                        "최소 5개 이상의 서로 다른 기하학적 형태 사용",
                        "형태들 간의 관계성을 고려할 것",
                        "전체적인 조화와 균형을 유지할 것",
                    ],
                },
                {
                    "number": 2,
                    "type": "혼합매체",
                    "content": "기하학적 요소를 조합하여 '{keyword}'의 개념을 시각화하시오.",
                    "conditions": [
                        "답안지는 가로로 작성할 것",
                        "다양한 재료 혼합 사용 가능",
                        "색채와 형태의 조화를 고려할 것",
                        "추상적 표현을 적극 활용할 것",
                    ],
                },
            ],
            "general_info": {
                "evaluation_criteria": [
                    "조형 감각",
                    "창의적 사고력",
                    "재료 활용 능력",
                    "추상적 표현력",
                    "전체적 완성도",
                ],
                "notes": [
                    "시험 시간은 각 문제당 2시간 30분씩 총 5시간",
                    "준비물은 연필, 색연필, 마커, 기타 드로잉 도구 자유",
                    "화지는 학교에서 제공",
                    "콜라주용 재료는 개인 지참 가능",
                ],
            },
            "base_keywords": ["기하학", "형태", "구성", "추상", "조형"],
        },
    ]

    # Select template based on request hash for consistency
    request_hash = hashlib.md5(f"{school.pk}-{department.pk}".encode()).hexdigest()
    template_index = int(request_hash[:2], 16) % len(mock_templates)
    template = mock_templates[template_index]

    # Create keyword string for template (remove unused variable)
    primary_keyword = keywords[0] if keywords else "변화와 소통"

    # Update problems content with actual keyword
    updated_problems = []
    for problem in template["problems"]:
        updated_problem = problem.copy()
        updated_problem["content"] = updated_problem["content"].format(
            keyword=primary_keyword
        )
        updated_problems.append(updated_problem)

    # Generate mock response with real API structure
    mock_response = {
        "id": 999999,  # Mock ID
        "year": 3000,  # AI generated year
        "exam_period": "정시",
        "title": template["title"].format(keyword=primary_keyword),
        "context": template["context"],
        "problems": updated_problems,
        "general_info": template["general_info"],
        "keywords": list(set(keywords + template["base_keywords"])),
        "school_name": school.name,
        "department_name": department.name,
        "is_ai_generated": True,  # Match real API
        "created_at": now().isoformat(),
        "mock_response": True,  # Additional flag to identify mock
    }

    return Response(mock_response, status=status.HTTP_200_OK)
