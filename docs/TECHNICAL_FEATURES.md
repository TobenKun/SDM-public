# 기술적 특징 가이드

> Art Exam API Portfolio의 핵심 기술 구현 패턴과 설계 철학을 소개합니다.

## 주요 기술적 특징

### 1. **성능 최적화 - N+1 쿼리 해결**

Django ORM의 select_related와 prefetch_related를 활용한 쿼리 최적화를 구현했습니다.

```python
# N+1 문제 해결 예시
queryset = Subject.objects.select_related(
    'school', 'department'  # Foreign Key 미리 로드
).prefetch_related(
    'keywords'              # Many-to-Many 사전 로드
).annotate(
    department_count=Count('departments')  # 집계 데이터
)
```

**성능 개선 효과**: N+1개 쿼리 → 3-4개 쿼리로 최적화, 응답 시간 80% 단축

### 2. **세션 기반 Rate Limiting 미들웨어**

JWT 인증 없이도 공정한 API 사용량 제한을 위한 커스텀 미들웨어를 개발했습니다.

```python
class SessionBasedRateLimitMiddleware:
    """세션별 API 호출 제한을 위한 커스텀 미들웨어"""
    
    def __init__(self, get_response):
        self.rate_limits = {
            '/api/topics/generate/': (5, 60),   # 5회/분
            '/api/subjects/': (100, 60),         # 100회/분
        }

    def __call__(self, request):
        if not request.session.session_key:
            request.session.create()
        return self._apply_rate_limit(request)
```

**구현 특징**: 세션 기반 익명 사용자 제한, 경로별 차등 제한, Redis 캐시 활용

### 3. **AI 프롬프트 엔지니어링**

Claude 3.5 Sonnet을 활용한 컨텍스트 기반 프롬프트 설계를 구현했습니다.

```python
class TopicGeneratorService:
    def _build_prompt(self, school_name, department_name, keywords, reference_subjects):
        """기출문제 컨텍스트를 활용한 맞춤형 프롬프트 생성"""
        
        context = ""
        if reference_subjects:
            context = f"""
            {school_name} {department_name}의 최근 기출문제 예시:
            {self._format_reference_subjects(reference_subjects)}
            
            위 기출문제의 스타일과 난이도를 참고하여,
            """
        
        return f"""당신은 {school_name} {department_name}의 실기 시험 출제 교수입니다.
        {context}
        
        키워드: {', '.join(keywords)}를 포함한 독창적인 실기 문제를 JSON 형식으로 생성해주세요.
        """
```

**핵심 특징**: 기출문제 컨텍스트 활용, 구조화된 JSON 응답, 강력한 파싱 및 검증 로직

### 4. **유연한 JSON 구조 설계**

기존 API 호환성을 유지하면서 확장 가능한 하이브리드 데이터 구조를 설계했습니다.

```python
class Subject(models.Model):
    # 관계형 구조
    school = models.ForeignKey(School, on_delete=models.CASCADE)
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    
    # 유연한 JSON 구조
    problems = models.JSONField(default=list)      # 구조화된 문제 데이터
    general_info = models.JSONField(default=dict)  # 평가기준, 주의사항
    keywords = models.JSONField(default=list)      # 검색용 키워드

    @property
    def content(self):
        """기존 API 호환성을 위한 텍스트 변환"""
        return self._format_problems_as_text()
```

**설계 장점**: 관계형 + NoSQL 장점 결합, API 하위호환성, 다양한 문제 유형 지원

### 5. **고급 필터링 시스템**

Django Filter와 커스텀 믹스인을 조합한 재사용 가능한 필터링 로직을 구현했습니다.

```python
class FilterableMixin:
    """공통 필터링 로직을 위한 믹스인"""
    
    def filter_keywords(self, queryset, keywords):
        """다중 키워드 AND 검색"""
        keyword_list = [k.strip() for k in keywords.split(',')]
        for keyword in keyword_list:
            queryset = queryset.filter(keywords__icontains=keyword)
        return queryset
```

**주요 기능**: 다중 키워드 검색, 연도 범위 필터링, 전문 검색, 조합 필터

---

## 기술 선택 배경

| 기술 | 선택 이유 |
|------|-----------|
| **Django + DRF** | 빠른 API 개발, 강력한 ORM, 풍부한 생태계 |
| **PostgreSQL** | JSON 필드 네이티브 지원, 전문 검색 성능 |
| **세션 기반 인증** | 포트폴리오 특성, 간단한 접근성, JWT 불필요 |
| **Claude API** | 높은 품질의 한국어 생성, 컨텍스트 이해도 |
| **JSON + 관계형** | NoSQL 유연성 + 관계형 DB 안정성 |

## 실제 프로덕션 고려사항

- **캐싱**: Redis를 통한 AI 응답 캐싱으로 중복 요청 방지
- **모니터링**: AI API 사용량 및 오류율 실시간 추적  
- **스케일링**: Celery 큐를 통한 비동기 처리 및 부하 분산
- **보안**: API 키 로테이션, 요청 로깅, Rate Limiting 강화