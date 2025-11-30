# Art Exam Topic Generator API (Portfolio)

> AI 기반 미술대학 입시 실기 문제 생성 시스템

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![Django](https://img.shields.io/badge/Django-5.2-092E20?style=flat&logo=django&logoColor=white)](https://djangoproject.com)
[![DRF](https://img.shields.io/badge/DRF-3.15-ff1709?style=flat&logo=django&logoColor=white)](https://django-rest-framework.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-336791?style=flat&logo=postgresql&logoColor=white)](https://postgresql.org)
[![Test Coverage](https://img.shields.io/badge/Coverage-72%25-brightgreen)](https://coverage.readthedocs.io)

## 프로젝트 개요

미술대학 입시생을 위한 AI 기반 실기 문제 생성 및 추천 시스템의 백엔드 API입니다.
실제 기출문제를 분석하여 학교·학과별 맞춤형 실기 주제를 자동 생성합니다.

### 핵심 기능

- **맞춤형 주제 생성**: Claude 3.5 Sonnet을 활용한 학교/학과별 AI 주제 생성
- **구조화된 데이터**: School → Department → Subject 관계형 설계
- **성능 최적화**: N+1 쿼리 방지, select_related/prefetch_related 활용
- **Rate Limiting**: 세션 기반 커스텀 미들웨어로 API 남용 방지
- **자동 문서화**: drf-spectacular를 통한 OpenAPI/Swagger 문서 생성
- **높은 테스트 커버리지**: 72% 커버리지의 체계적인 테스트

## 기술 스택

**Backend Framework**
- Django 5.2 + Django REST Framework 3.15
- PostgreSQL (프로덕션) / SQLite (개발)

**AI & External Services**
- Anthropic Claude 3.5 Sonnet API
- 프롬프트 엔지니어링을 통한 맞춤형 주제 생성

**DevOps & Quality**
- GitHub Actions CI/CD 파이프라인
- Coverage.py (72% 테스트 커버리지)
- Black, isort, flake8 코드 품질 관리

## 시스템 아키텍처

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend API   │    │   AI Service    │
│   (React/Vue)   │◄──►│   Django + DRF  │◄──►│ Claude 3.5 Sonnet│
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                        ┌───────▼────────┐
                        │   PostgreSQL   │
                        │   Database     │
                        └────────────────┘
```

**데이터베이스 구조**: School → Department → Subject (1:N 관계)  
**JSON 필드**: 유연한 문제 구조 (problems, general_info, keywords)

## API 엔드포인트

```http
GET    /api/schools/                    # 학교 목록
GET    /api/schools/{id}/departments/   # 학교별 학과 목록
GET    /api/subjects/                   # 실기 문제 목록 (필터링 지원)
POST   /api/topics/generate/            # AI 주제 생성
GET    /health/detailed/                # 서비스 헬스체크
```

**필터링 지원**: school_id, department_id, year, exam_period, keywords 등

## 테스트 현황

- **총 62개 테스트** 모두 통과
- **72% 코드 커버리지** 달성
- **주요 테스트 영역**: 모델, API, AI 서비스, Rate Limiting

```bash
# 커버리지 리포트 예시
api/views.py                       156      1    99%
models/art_models.py                89      2    98%  
ai_generator/generator.py           141     11    92%
api/middleware.py                   68      4    94%
```

## 주요 성과

**기술적 성과**
- **N+1 쿼리 해결**: select_related, prefetch_related로 DB 최적화
- **커스텀 미들웨어**: 세션 기반 Rate Limiting 독자 개발  
- **AI 프롬프트 엔지니어링**: 기출문제 컨텍스트 기반 생성 알고리즘
- **API 설계**: RESTful 원칙 준수한 확장 가능한 구조

**개발 프로세스**
- **TDD 접근**: 72% 테스트 커버리지로 안정적 품질 확보
- **CI/CD 파이프라인**: GitHub Actions 자동화
- **코드 품질**: Black, isort, flake8 일관된 스타일

## 상세 문서

| 문서 | 내용 |
|------|------|
| **[기술적 특징](docs/TECHNICAL_FEATURES.md)** | 성능 최적화, Rate Limiting, AI 통합 등 핵심 구현 패턴 |
| **[API 스키마](docs/api-schema.yaml)** | OpenAPI 3.0 규격 전체 API 문서화 |
| **[코드 구조](docs/CODE_STRUCTURE.md)** | 디렉토리 구조, 아키텍처 패턴, 설계 철학 |
| **[시스템 아키텍처](docs/ARCHITECTURE.md)** | 전체 시스템 설계, 배포 환경, 확장 전략 |
| **[기술적 의사결정](docs/TECHNICAL_DECISIONS.md)** | 기술 선택 이유, 트레이드오프 분석 |

## 포트폴리오 노트

본 레포지토리는 **포트폴리오 목적**으로 핵심 코드와 기술 스택을 보여주기 위해 제작되었습니다.

**변경사항**
- **보안**: API 키, 민감 데이터를 환경변수 예시로 대체
- **구조 유지**: 핵심 아키텍처와 로직은 원본과 동일  
- **기능 시연**: AI 서비스 통합 구조와 패턴 보여줌

**실제 프로덕션 차이점**
- **AI API**: 실제 Claude 3.5 Sonnet API 연동 (35개 실제 기출문제 보유)
- **인프라**: AWS EC2, PostgreSQL, Nginx 구성
- **모니터링**: Sentry 에러 트래킹, CloudWatch 로그

