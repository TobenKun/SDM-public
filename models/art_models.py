from django.db import models


class School(models.Model):
    name = models.CharField(
        max_length=100, verbose_name="학교명", help_text="대학 이름"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "학교"
        verbose_name_plural = "학교"
        ordering = ["name"]

    def __str__(self) -> str:
        return str(self.name)


class Department(models.Model):
    school = models.ForeignKey(
        School,
        on_delete=models.CASCADE,
        related_name="departments",
        verbose_name="학교",
    )
    name = models.CharField(
        max_length=100,
        verbose_name="학과명",
        help_text="학과 이름 (예: 디자인학부, 회화과)",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "학과"
        verbose_name_plural = "학과"
        ordering = ["school", "name"]
        unique_together = ["school", "name"]

    def __str__(self) -> str:
        return f"{self.school.name} - {self.name}"


class Subject(models.Model):
    EXAM_PERIOD_CHOICES = [
        ("정시", "정시"),
        ("수시", "수시"),
        ("편입", "편입"),
        ("기타", "기타"),
    ]

    school = models.ForeignKey(
        School,
        on_delete=models.CASCADE,
        related_name="subjects",
        verbose_name="학교",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name="subjects",
        verbose_name="학과",
    )
    year = models.IntegerField(
        verbose_name="출제 연도",
        help_text="실기 문제가 출제된 연도",
        default=2024,
    )
    exam_period = models.CharField(
        max_length=20,
        choices=EXAM_PERIOD_CHOICES,
        verbose_name="전형 구분",
        help_text="정시, 수시, 편입 등",
        default="정시",
    )
    title = models.CharField(
        max_length=200, verbose_name="주제 제목", help_text="실기 문제의 제목"
    )
    context = models.TextField(
        null=True,
        blank=True,
        verbose_name="문제 배경/지문",
        help_text="문제의 배경 설명이나 지문",
    )
    problems = models.JSONField(
        default=list,
        verbose_name="문제 목록",
        help_text="각 세부 문제들의 구조화된 데이터",
    )
    general_info = models.JSONField(
        default=dict,
        verbose_name="일반 정보",
        help_text="평가기준, 주의사항 등의 구조화된 데이터",
    )
    keywords = models.JSONField(
        default=list,
        blank=True,
        verbose_name="키워드",
        help_text="주제 관련 키워드 목록",
    )
    is_ai_generated = models.BooleanField(
        default=False,
        verbose_name="AI 생성 여부",
        help_text="AI로 생성된 문제인지 실제 기출문제인지 구분",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # 기존 API 호환성을 위한 프로퍼티들
    @property
    def content(self):
        """기존 API 호환성을 위한 content 프로퍼티"""
        if not self.problems:
            return ""

        content_parts = []
        if self.context:
            content_parts.append(self.context)

        for problem in self.problems:
            problem_text = (
                f"{problem.get('number', '')}. {problem.get('type', '')}:\n"
                f"{problem.get('content', '')}"
            )
            content_parts.append(problem_text)

        return "\n\n".join(content_parts)

    @property
    def conditions(self):
        """기존 API 호환성을 위한 conditions 프로퍼티"""
        conditions_parts = []

        # problems의 conditions 수집
        for problem in self.problems:
            if problem.get("conditions"):
                conditions_parts.extend(problem["conditions"])

        # general_info의 notes 수집
        if self.general_info.get("notes"):
            conditions_parts.extend(self.general_info["notes"])

        return "\n".join(f"- {cond}" for cond in conditions_parts)

    class Meta:
        verbose_name = "실기 문제"
        verbose_name_plural = "실기 문제"
        ordering = ["-year", "-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.school.name} {self.year}년)"
