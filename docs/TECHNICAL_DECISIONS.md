# Technical Decisions

이 문서는 Art Exam Topic Generator 프로젝트에서 내린 주요 기술적 의사결정들과 그 이유를 설명합니다.

## Architecture Decisions

### 1. Django + Django REST Framework 선택

**Decision**: Django 5.2 + Django REST Framework 3.15 사용

**Reasoning**:

- **Rapid Development**: Django의 "배터리 포함" 철학으로 빠른 개발 가능
- **ORM 파워**: 복잡한 관계형 데이터를 쉽게 다룰 수 있는 Django ORM
- **DRF 생태계**: REST API 구축을 위한 완성도 높은 도구
- **확장성**: 대용량 트래픽에도 대응 가능한 아키텍처

**Alternatives Considered**:

- FastAPI: 더 높은 성능이지만 Django의 성숙한 생태계가 더 중요
- Flask: 가벼우지만 기능이 부족하고 구조화가 어려움
- Node.js: JavaScript 통일성이지만 AI 서비스 연동에서 Python이 유리

### 2. PostgreSQL vs SQLite

**Decision**: 개발환경 SQLite, 프로덕션 PostgreSQL

**Reasoning**:

- **Development**: SQLite로 빠른 로컬 개발
- **Production**: PostgreSQL의 JSONB 지원으로 구조화된 데이터 효율적 처리
- **Scalability**: PostgreSQL의 확장성과 성능
- **JSON Operations**: 실기 문제의 복잡한 구조를 JSONB로 효율적 저장

```python
# PostgreSQL JSONB 활용 예시
subjects = Subject.objects.filter(
    problems__contains=[{"type": "기초디자인"}]
)
```

## Data Modeling Decisions

### 3. JSONField 활용한 유연한 데이터 구조

**Decision**: 실기 문제 데이터를 JSONField로 저장

**Before (관계형 접근)**:

```python
class Problem(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    number = models.IntegerField()
    type = models.CharField(max_length=50)
    content = models.TextField()

class Condition(models.Model):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE)
    condition = models.TextField()
```

**After (JSON 접근)**:

```python
class Subject(models.Model):
    problems = models.JSONField(default=list)  # 구조화된 데이터
    general_info = models.JSONField(default=dict)
    keywords = models.JSONField(default=list)
```

**Reasoning**:

- **Flexibility**: 학교/학과별로 다른 문제 형식에 유연하게 대응
- **Performance**: 복잡한 JOIN 없이 단일 쿼리로 전체 문제 데이터 조회
- **Maintainability**: 새로운 필드 추가가 스키마 변경 없이 가능
- **API Response**: JSON 구조 그대로 API 응답 가능

### 4. 기존 API 호환성을 위한 @property 패턴

**Decision**: JSONField 도입 후에도 기존 API 호환성 유지

```python
class Subject(models.Model):
    problems = models.JSONField(default=list)  # 새로운 구조

    @property
    def content(self):
        """기존 API 호환성을 위한 content 프로퍼티"""
        if not self.problems:
            return ""

        content_parts = []
        for problem in self.problems:
            problem_text = f"{problem.get('type', '')}:\n{problem.get('content', '')}"
            content_parts.append(problem_text)

        return "\n\n".join(content_parts)

    @property
    def conditions(self):
        """기존 API 호환성을 위한 conditions 프로퍼티"""
        conditions_parts = []
        for problem in self.problems:
            if problem.get("conditions"):
                conditions_parts.extend(problem["conditions"])
        return "\n".join(f"- {cond}" for cond in conditions_parts)
```

**Reasoning**:

- **Backward Compatibility**: 기존 클라이언트 코드 수정 없이 새 구조 도입
- **Migration Strategy**: 점진적 마이그레이션 가능
- **Dual Support**: 새/구 API 형태 모두 지원

## Performance Optimization Decisions

### 5. Database Query 최적화 전략

**Decision**: Django ORM 최적화 기법 적극 활용

**Alternatives Considered**:
- Raw SQL 쿼리: 복잡도 증가, ORM 장점 상실
- 캐싱 우선 접근: 데이터 일관성 문제
- 쿼리 최적화 무시: 스케일링 시 성능 병목

**Reasoning**:
- **Development Speed**: ORM 생산성 유지하면서 성능 확보
- **Maintainability**: Raw SQL 대비 유지보수성 우수
- **Scalability**: 트래픽 증가에 대한 선제적 대응

### 6. 필터링 아키텍처 설계

**Decision**: Mixin 패턴으로 필터링 로직 재사용

**Alternatives Considered**:
- django-filter 라이브러리: 과도한 복잡성, 커스텀 로직 구현 어려움
- ViewSet별 개별 구현: 코드 중복 발생
- Global 필터 함수: 객체지향적 설계와 맞지 않음

**Reasoning**:
- **Reusability**: 다양한 ViewSet에서 일관된 필터링 로직 재사용
- **Extensibility**: 새로운 필터 조건 추가 용이
- **Testing**: 필터링 로직의 단위 테스트 가능

## AI Service Integration Decisions

### 7. Claude 3.5 Sonnet 선택

**Decision**: Anthropic Claude 3.5 Sonnet API 사용

**Reasoning**:

- **Korean Language**: 한국어 처리 능력이 뛰어남
- **Creative Writing**: 창의적 문제 생성에 특화
- **JSON Output**: 구조화된 출력 요청에 안정적으로 응답
- **Context Understanding**: 기출문제 컨텍스트 이해 능력

**Alternatives Considered**:

- OpenAI GPT-4: 비싸고 한국어 특화도가 상대적으로 낮음
- Google Bard: API 안정성이 떨어짐
- 오픈소스 모델: 품질이 상업적 모델에 비해 아직 부족

### 8. AI 프롬프트 설계 전략

**Decision**: 컨텍스트 기반 프롬프트 + 구조화된 응답 요청

**Alternatives Considered**:
- Generic 프롬프트: 품질 일관성 부족
- Template 기반: 창의성 제한
- Few-shot Learning: API 비용 과다

**Reasoning**:
- **Quality**: 학과별 특성과 기출문제 패턴 반영으로 높은 품질 확보
- **Consistency**: 학교/학과별 일관된 출제 스타일 유지
- **Cost-Effectiveness**: Context injection이 few-shot보다 토큰 효율적

## Rate Limiting & Security Decisions

### 9. Rate Limiting 전략

**Decision**: 세션 기반 커스텀 미들웨어 구현

**Alternatives Considered**:
- IP 기반: 공유 네트워크에서 불공정
- JWT 기반: 포트폴리오 성격상 과도한 복잡성
- django-ratelimit: 세션 지원 부족

**Reasoning**:
- **Accessibility**: 로그인 없이도 공정한 사용량 제한
- **Privacy**: IP 수집 없이 익명성 보장
- **Portfolio Fit**: 데모 환경에 적합한 간단한 접근법

**Alternatives Considered**:

- IP-based: Shared network에서 불공정
- django-ratelimit: 외부 의존성 추가, 커스텀 요구사항 대응 어려움

### 11. API 키 관리 전략

**Decision**: 환경변수 + .env 파일 조합

```python
# Production
ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY')
if not ANTHROPIC_API_KEY:
    raise ValueError("ANTHROPIC_API_KEY environment variable is required")

# Development
from decouple import config
ANTHROPIC_API_KEY = config('ANTHROPIC_API_KEY', default='')
```

**Reasoning**:

- **Security**: 하드코딩 방지, 소스코드에 민감정보 없음
- **Environment Separation**: 개발/스테이징/프로덕션별 다른 키 사용
- **Deployment**: 배포 환경에 맞는 유연한 설정
- **Team Collaboration**: .env.example로 필요한 변수 명시

## Testing Decisions

### 12. 테스트 전략

**Decision**: Django TestCase + API 테스트 + 72% 커버리지 목표

```python
class TopicGenerationAPITest(APITestCase):
    def setUp(self):
        self.school = School.objects.create(name="Test University")
        self.department = Department.objects.create(
            school=self.school, name="디자인과"
        )

    def test_generate_topic_success(self):
        """AI 주제 생성 성공 케이스"""
        data = {
            'school_id': self.school.id,
            'department_id': self.department.id,
            'keywords': ['창의성', '공간감']
        }

        response = self.client.post('/api/topics/generate/', data, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertIn('title', response.json()['data'])

    def test_rate_limiting(self):
        """Rate limiting 테스트"""
        for _ in range(11):  # 제한보다 많이 요청
            response = self.client.post('/api/topics/generate/', self.valid_data)

        self.assertEqual(response.status_code, 429)
```

**Reasoning**:

- **Comprehensive Coverage**: 모델, 뷰, 서비스 로직 모두 테스트
- **API Testing**: 실제 API 엔드포인트 동작 검증
- **Edge Cases**: Rate limiting, 에러 상황 등 예외 케이스 포함
- **CI Integration**: GitHub Actions에서 자동 실행

### 13. Mock vs Real API 테스트

**Decision**: AI 서비스는 Mock, 나머지는 Real 테스트

```python
class TestTopicGeneratorService(TestCase):
    @patch('services.ai_topic_generator.Anthropic')
    def test_generate_topic_with_mock(self, mock_anthropic):
        """Mock을 사용한 AI 서비스 테스트"""
        # Mock 응답 설정
        mock_response = Mock()
        mock_response.content = [Mock(text='{"title": "Test Topic"}')]
        mock_anthropic.return_value.messages.create.return_value = mock_response

        service = TopicGeneratorService()
        result = service.generate_topic("서울대학교", "디자인과")

        self.assertEqual(result['title'], "Test Topic")
```

**Reasoning**:

- **Cost Control**: 실제 AI API 호출시 비용 발생 방지
- **Speed**: Mock 테스트가 훨씬 빠름
- **Reliability**: 외부 서비스 장애와 무관한 테스트
- **Isolation**: 비즈니스 로직만 순수하게 테스트

## DevOps Decisions

### 14. CI/CD 파이프라인

**Decision**: GitHub Actions 사용

```yaml
name: CI/CD Pipeline
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: pip install -r requirements/test.txt

      - name: Run tests with coverage
        run: |
          coverage run --source='.' manage.py test
          coverage report --fail-under=70

      - name: Code quality checks
        run: |
          black --check .
          flake8 .
          pyright
```

**Reasoning**:

- **Free for Open Source**: GitHub Actions는 퍼블릭 저장소에서 무료
- **Integration**: GitHub과의 자연스러운 통합
- **Flexibility**: 다양한 액션과 커스텀 워크플로우 지원
- **Parallel Jobs**: 테스트, 린팅, 배포를 병렬로 실행

### 15. 코드 품질 도구 조합

**Decision**: Black + isort + flake8 + pyright 조합

```toml
# pyproject.toml
[tool.black]
line-length = 88
target-version = ['py311']

[tool.isort]
profile = "black"
multi_line_output = 3

[tool.pyright]
include = ["src"]
exclude = ["**/migrations/**", "**/node_modules/**"]
typeCheckingMode = "basic"
```

**Reasoning**:

- **Black**: 코드 포맷팅 자동화, 일관된 스타일 유지
- **isort**: import 문 정리 자동화
- **flake8**: PEP8 준수 및 코드 품질 검사
- **pyright**: 타입 체킹으로 런타임 오류 사전 발견

## Future Considerations

### 16. 확장성 고려사항

**Microservices Migration Path**:

```
현재: Monolithic Django App
    ↓
Phase 1: Service 분리 (AI Service 독립)
    ↓
Phase 2: API Gateway 도입
    ↓
Phase 3: Event-driven Architecture
```

**Caching Strategy**:

```python
# 향후 Redis 도입 계획
@cache_page(60 * 15)  # 15분 캐싱
def get_subjects_view(request):
    # 자주 조회되는 문제 목록 캐싱
    pass

@cached_property
def expensive_computation(self):
    # 비용이 큰 계산 결과 캐싱
    pass
```

**Database Optimization**:

- 읽기 전용 복제본 추가
- 파티셔닝 전략 (년도별, 학교별)
- 인덱스 최적화

이러한 기술적 의사결정들은 프로젝트의 요구사항, 성능 목표, 개발 속도 등을 종합적으로 고려하여 내려졌으며, 향후 서비스 성장에 따라 지속적으로 재검토될 예정입니다.

