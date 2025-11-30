# 코드 구조 가이드

> Art Exam API Portfolio의 핵심 아키텍처 패턴과 프로덕션 레벨 설계 원칙을 소개합니다.

## 아키텍처 개요

Django + DRF 기반의 **계층화 아키텍처**로 설계하여 관심사 분리, 테스트 가능성, 확장성을 확보했습니다.

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   API Layer     │    │ Service Layer   │    │  Model Layer    │
│   (views.py)    │◄──►│(ai_generator.py)│◄──►│(art_models.py)  │
│                 │    │                 │    │                 │
│ • ViewSets      │    │ • Business      │    │ • Domain        │
│ • Serializers   │    │   Logic         │    │   Models        │
│ • Middleware    │    │ • External APIs │    │ • Data Access   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

---

## 핵심 디렉토리 구조

```
art-exam-api-portfolio/
├── api/                          # REST API 계층
│   ├── views.py                  # ViewSets, API 엔드포인트
│   ├── serializers.py            # 데이터 직렬화, 검증
│   ├── middleware.py             # Rate Limiting 미들웨어
│   └── mixins.py                 # 재사용 API 로직
├── models/                       # 데이터 모델 계층  
│   └── art_models.py             # 도메인 모델 (School-Department-Subject)
├── services/                     # 비즈니스 로직 계층
│   ├── ai_topic_generator.py     # AI 서비스 통합
│   └── formatters.py             # 데이터 포맷터
├── config/                       # Django 설정
│   ├── settings/                 # 환경별 설정 분리
│   └── urls.py                   # URL 라우팅
├── tests/                        # 테스트 스위트 (72% 커버리지)
│   ├── test_api.py              # API 테스트
│   ├── test_models.py           # 모델 테스트  
│   └── test_services.py         # 서비스 테스트
└── docs/                         # 기술 문서화
    ├── api-schema.yaml          # OpenAPI 스키마
    ├── ARCHITECTURE.md          # 시스템 아키텍처
    └── TECHNICAL_FEATURES.md    # 기술 구현 세부사항
```

---

## 핵심 설계 패턴

### 1. **계층화 아키텍처 (Layered Architecture)**

각 계층이 명확한 책임을 가지고 하위 계층에만 의존하는 구조입니다.

```python
# API Layer - 단순히 요청/응답 처리
class SubjectViewSet(viewsets.ReadOnlyModelViewSet):
    def get_queryset(self):
        return Subject.objects.select_related('school', 'department')

# Service Layer - 비즈니스 로직 처리  
class TopicGeneratorService:
    def generate_topic(self, school_name, department_name, keywords):
        # AI API 호출, 프롬프트 생성, 응답 파싱 등

# Model Layer - 데이터 접근 및 도메인 로직
class Subject(models.Model):
    def has_keyword(self, keyword):  # 도메인 로직
        return any(keyword.lower() in k.lower() for k in self.keywords)
```

### 2. **의존성 주입 (Dependency Injection)**

테스트 가능한 설계를 위해 외부 의존성을 주입받는 패턴을 사용합니다.

```python
class TopicGeneratorService:
    def __init__(self, api_client=None, cache=None):
        # 테스트 시 Mock 객체 주입 가능
        self.client = api_client or self._create_client()
        self.cache = cache or self._create_cache()
```

### 3. **Repository 패턴 (Django QuerySet 활용)**

복잡한 쿼리 로직을 재사용 가능하게 캡슐화합니다.

```python
class SubjectQuerySet(models.QuerySet):
    def with_relations(self):
        """관계 데이터 사전 로드"""
        return self.select_related('school', 'department')
    
    def by_keywords(self, keywords):
        """키워드 기반 필터링"""
        query = Q()
        for keyword in keywords:
            query |= Q(keywords__icontains=keyword)
        return self.filter(query)

class Subject(models.Model):
    objects = SubjectQuerySet.as_manager()

# 사용 예시
subjects = Subject.objects.with_relations().by_keywords(['창의성', '표현'])
```

### 4. **Strategy 패턴 (Serializer 전략)**

상황에 따라 다른 직렬화 전략을 사용합니다.

```python
class SubjectViewSet(viewsets.ReadOnlyModelViewSet):
    def get_serializer_class(self):
        if self.action == 'list':
            return SubjectListSerializer    # 목록용 (간소화)
        elif self.action == 'retrieve':
            return SubjectDetailSerializer  # 상세용 (전체 필드)
        return SubjectSerializer           # 기본
```

### 5. **Factory 패턴 (프롬프트 생성)**

학과별로 다른 프롬프트 생성 전략을 사용합니다.

```python
class PromptFactory:
    @staticmethod
    def create_prompt(department_type: str, **kwargs) -> str:
        if "디자인" in department_type:
            return DesignPromptBuilder().build(**kwargs)
        elif "회화" in department_type:
            return PaintingPromptBuilder().build(**kwargs)
        return DefaultPromptBuilder().build(**kwargs)
```

---

## 핵심 구현 특징

### 1. **하이브리드 데이터 모델**

관계형 DB의 안정성과 NoSQL의 유연성을 결합했습니다.

```python
class Subject(models.Model):
    # 관계형 구조
    school = models.ForeignKey(School, on_delete=models.CASCADE)
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    
    # JSON 구조로 유연성 확보
    problems = models.JSONField(default=list)      # 다양한 문제 구조
    general_info = models.JSONField(default=dict)  # 확장 가능한 메타데이터
    keywords = models.JSONField(default=list)      # 동적 키워드
```

### 2. **성능 최적화 쿼리**

N+1 쿼리 문제를 해결하고 데이터베이스 성능을 최적화했습니다.

```python
# Before: N+1 쿼리 문제
subjects = Subject.objects.all()  # 1개 쿼리
for subject in subjects:
    print(subject.school.name)     # +N개 쿼리

# After: 최적화된 쿼리  
subjects = Subject.objects.select_related('school', 'department')  # 1개 쿼리
for subject in subjects:
    print(subject.school.name)     # 추가 쿼리 없음
```

### 3. **세션 기반 Rate Limiting**

JWT 없이도 공정한 API 사용량 제한을 구현했습니다.

```python
class SessionBasedRateLimitMiddleware:
    def __call__(self, request):
        if not request.session.session_key:
            request.session.create()
        
        return self._apply_rate_limit(request)  # Redis 기반 카운팅
```

### 4. **컨텍스트 기반 AI 프롬프트**

기출문제를 컨텍스트로 활용한 맞춤형 주제 생성을 구현했습니다.

```python
def _build_prompt(self, school_name, department_name, keywords, reference_subjects):
    context = ""
    if reference_subjects:
        context = f"""
        {school_name} {department_name}의 최근 기출문제 스타일:
        {self._format_reference_subjects(reference_subjects)}
        
        위 스타일을 참고하여,
        """
    
    return f"""당신은 {school_name} {department_name}의 교수입니다.
    {context}
    키워드: {keywords}를 포함한 독창적인 문제를 JSON으로 생성해주세요."""
```

---

## 테스트 전략

### 1. **계층별 테스트**

각 계층에 맞는 테스트 전략을 적용했습니다.

```python
# Unit Test - 서비스 로직 테스트
class TopicGeneratorServiceTest(TestCase):
    def setUp(self):
        self.mock_client = Mock()
        self.service = TopicGeneratorService(api_client=self.mock_client)
    
    def test_generate_topic_success(self):
        # Mock 응답 설정 → 서비스 호출 → 결과 검증

# Integration Test - API 엔드포인트 테스트  
class SubjectAPITest(APITestCase):
    def test_subject_list_with_filtering(self):
        # 테스트 데이터 생성 → API 호출 → 응답 검증
```

### 2. **의존성 격리**

외부 API 의존성을 Mock으로 격리하여 안정적인 테스트를 구현했습니다.

```python
@patch('services.ai_topic_generator.anthropic.Anthropic')
def test_ai_service_integration(self, mock_anthropic):
    # AI API를 Mock으로 대체하여 테스트
```

---

## 환경별 설정 관리

### 설정 분리 전략

환경별로 설정을 분리하여 보안과 유지보수성을 확보했습니다.

```python
# config/settings/base.py - 공통 설정
INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# config/settings/development.py  
from .base import *
DEBUG = True
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3'}}

# config/settings/production.py
from .base import *  
DEBUG = False
DATABASES = {'default': dj_database_url.parse(env('DATABASE_URL'))}
```

---

## 확장성 고려사항

### 1. **모듈화된 구조**
- 각 기능이 독립적인 모듈로 분리
- 새로운 AI 모델 추가 시 서비스 계층만 수정
- 다양한 클라이언트 지원을 위한 API 계층 확장

### 2. **캐시 전략**  
- Redis를 통한 AI 응답 캐싱
- 세션 기반 Rate Limiting 상태 관리
- 자주 조회되는 학교/학과 데이터 캐싱

### 3. **비동기 처리 준비**
- Celery를 통한 백그라운드 작업 처리
- AI 주제 생성의 비동기 처리
- 대량 데이터 처리 작업 큐잉

---

이 구조는 **실제 프로덕션 환경에서 검증된 패턴들**을 포트폴리오로 시연하며,  
**엔터프라이즈급 코드 품질**과 **확장 가능한 아키텍처 설계 능력**을 보여줍니다.