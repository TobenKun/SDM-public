# System Architecture (Portfolio)

> **포트폴리오 노트**: 이 문서는 실제 프로덕션 환경에서 구현한 시스템 아키텍처 설계를 보여줍니다.  
> **아키텍처 패턴, 성능 최적화 전략, 확장성 고려사항**에 중점을 두어 검토해주세요.

## Overview

Art Exam Topic Generator는 AI 기반 미술대학 입시 실기 문제 생성 시스템으로, Django REST Framework를 기반으로 한 확장 가능한 백엔드 아키텍처를 설계했습니다.

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend Layer                           │
│    ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│    │   React     │  │    Vue.js   │  │   Mobile    │            │
│    │     App     │  │     App     │  │     App     │            │
│    └─────────────┘  └─────────────┘  └─────────────┘            │
└─────────────────────────────────────────────────────────────────┘
                              │
                        HTTP/HTTPS + JSON
                              │
┌─────────────────────────────────────────────────────────────────┐
│                       API Gateway Layer                         │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │                    Django + DRF                         │   │
│   │  ┌───────────────┐  ┌─────────────┐  ┌──────────────┐   │   │
│   │  │   REST API    │  │ Rate Limit  │  │ CORS Handler │   │   │
│   │  │   Endpoints   │  │ Middleware  │  │              │   │   │
│   │  └───────────────┘  └─────────────┘  └──────────────┘   │   │
│   └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                   ┌──────────┴──────────┐
                   │                     │
┌─────────────────────────────┐  ┌─────────────────────────────┐
│      Business Logic         │  │      External Services      │
│   ┌─────────────────────┐   │  │   ┌─────────────────────┐   │
│   │   Topic Generator   │   │  │   │  Anthropic Claude   │   │
│   │     Service         │   │  │   │   3.5 Sonnet API    │   │
│   │                     │   │  │   └─────────────────────┘   │
│   │ - Prompt Builder    │   │  └─────────────────────────────┘
│   │ - Context Analyzer  │   │
│   │ - Response Parser   │   │
│   └─────────────────────┘   │
└─────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                       Data Layer                                │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │                    PostgreSQL                           │   │
│   │   ┌───────────┐  ┌─────────────┐  ┌─────────────────┐   │   │
│   │   │  Schools  │  │ Departments │  │    Subjects     │   │   │
│   │   │   Table   │  │    Table    │  │     Table       │   │   │
│   │   └───────────┘  └─────────────┘  └─────────────────┘   │   │
│   └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## 핵심 아키텍처 레이어

### 1. API 계층 (Django + DRF)
- ViewSet과 커스텀 시리얼라이저를 활용한 RESTful API 설계
- API 보호를 위한 세션 기반 rate limiting 미들웨어
- 교차 출처 리소스 공유를 위한 CORS 설정

### 2. 비즈니스 로직 계층  
- Claude 3.5 Sonnet 통합 AI 주제 생성 서비스
- 미술 학과별 특성을 반영한 컨텍스트 인식 프롬프트 구축
- 구조화된 응답 파싱과 포괄적인 오류 처리

### 3. 데이터 계층
- 하이브리드 스키마 설계 (관계형 + JSON 필드)
- 전략적 인덱싱을 통한 쿼리 최적화
- Django ORM 모범 사례를 활용한 N+1 쿼리 방지

## 적용된 설계 패턴

### 1. Repository 패턴 - 재사용 가능한 필터링 로직
- 여러 뷰에서 공통 필터링 로직 재사용
- 테스트 가능한 비즈니스 로직 분리
- QuerySet 최적화와 데이터 접근 추상화

### 2. Strategy 패턴 - AI 응답 파싱
- JSON 파싱 우선, 텍스트 파싱 fallback 전략
- 다양한 AI 응답 형식에 유연하게 대응
- 파싱 실패 시에도 안정적인 서비스 제공

### 3. Factory 패턴 - 프롬프트 생성
- 학과별 특화된 프롬프트 생성 전략
- 확장 가능한 프롬프트 빌더 아키텍처
- 새로운 학과 추가 시 최소한의 코드 변경

### 2. Strategy Pattern for AI Response Parsing

```python
class ResponseParser:
    def parse(self, response: str) -> Dict:
        # Try JSON parsing first
        try:
            return self._json_parse(response)
        except JSONDecodeError:
            # Fallback to manual parsing
            return self._manual_parse(response)
```

### 3. Factory Pattern for Prompt Building

```python
class PromptFactory:
    @staticmethod
    def create_prompt(department_type: str, **kwargs) -> str:
        if "디자인" in department_type:
            return DesignPromptBuilder().build(**kwargs)
        elif "서양화" in department_type:
            return WesternPaintingPromptBuilder().build(**kwargs)
        elif "동양화" in department_type:
            return OrientalPaintingPromptBuilder().build(**kwargs)
```

## 성능 고려사항

### 1. 데이터베이스 최적화
- **인덱싱**: 기본키, 외래키, 자주 조회되는 필드에 인덱스 적용
- **쿼리 최적화**: select_related()와 prefetch_related() 활용
- **커넥션 풀링**: Django 내장 커넥션 풀링 활용

### 2. API 성능 최적화  
- **페이지네이션**: 기본 20개 항목 per page
- **필드 선택**: 필요한 필드만 반환하여 응답 크기 최소화
- **캐싱**: Rate limiting을 위한 세션 기반 캐싱

### 3. 메모리 관리
- **지연 QuerySet**: Django의 지연 평가 활용
- **제너레이터 사용**: 대용량 데이터 처리 시 메모리 효율성
- **응답 스트리밍**: 큰 JSON 응답에 대한 스트리밍 처리

## 보안 아키텍처

### 보안 구현 전략
- **입력 검증**: 필드 제약이 포함된 시리얼라이저 기반 포괄적 검증
- **Rate Limiting**: API 남용 방지를 위한 세션 기반 미들웨어 (5회/5분)
- **CORS 보호**: 안전한 교차 도메인 요청을 위한 허용 출처 설정

## 확장성 고려사항

### 1. 수평적 확장
- **무상태 API**: 데이터베이스 외 서버 측 상태 없음
- **로드 밸런서 지원**: 다중 Django 인스턴스 지원 준비
- **데이터베이스 샤딩**: 향후 파티션 전략 고려

### 2. 캐싱 전략
- **개발 환경**: Rate limiting을 위한 Django 내장 세션 캐싱
- **운영 환경**: 분산 캐싱과 세션 저장을 위한 Redis 통합
- **향후 계획**: 자주 요청되는 데이터에 대한 애플리케이션 레벨 캐싱

### 3. 비동기 처리
- **현재 상태**: 최적화된 응답 시간의 동기 API 요청
- **향후 계획**: 백그라운드 주제 생성 작업을 위한 Celery 통합
- **확장성**: 대용량 요청 처리를 위한 큐 기반 처리

## Monitoring and Logging

### 모니터링 전략
- **애플리케이션 로깅**: 주제 생성 생명주기에 대한 구조화된 로깅
- **성능 모니터링**: 개발용 Django Debug Toolbar, 운영용 커스텀 미들웨어
- **오류 추적**: 향후 Sentry 통합을 포함한 포괄적 예외 처리

## Deployment Architecture

### 1. 개발 환경 아키텍처 설계

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Django    │    │   SQLite    │    │  Mock AI    │
│ Dev Server  │◄──►│  Database   │    │   Service   │
│  (Port 8000)│    │   (Local)   │    │ (Portfolio) │
└─────────────┘    └─────────────┘    └─────────────┘
```

### 2. 실제 프로덕션 환경 아키텍처

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│    Nginx    │    │  Gunicorn   │    │ PostgreSQL  │    │  Claude API │
│Load Balancer│◄──►│Django + DRF │◄──►│  Database   │◄──►│   Service   │
│  (Port 80)  │    │  (WSGI)     │    │(Production) │    │(Anthropic)  │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
```

> **실제 구현 사항**: 위 프로덕션 아키텍처는 실제 운영 환경에서 구축한 구성이며,  
> AWS EC2 + RDS PostgreSQL + Application Load Balancer 조합으로 구현되었습니다.

### 3. 컨테이너 아키텍처 (향후 계획)
- **Docker Compose**: Django, PostgreSQL, Redis로 구성된 멀티 컨테이너 설정
- **서비스 종속성**: 적절한 컨테이너 오케스트레이션과 헬스 체크
- **환경 격리**: 일관된 개발 및 운영 환경 구성

## Future Enhancements

### 1. 마이크로서비스 아키텍처
- **API Gateway**: Kong 또는 AWS API Gateway 도입
- **서비스 메시**: 서비스 간 통신을 위한 Istio 적용  
- **이벤트 중심**: 비동기 통신을 위한 Apache Kafka 활용

### 2. 고급 AI 기능
- **모델 미세조정**: 학교별 특화 Claude 모델 개발
- **멀티모달 AI**: 미술 참고 자료 이미지 분석 기능
- **추천 엔진**: ML 기반 주제 추천 시스템

### 3. 실시간 기능
- **WebSocket 지원**: 실시간 주제 생성 업데이트
- **협업 기능**: 다중 사용자 공동 작업 환경
- **라이브 채팅**: 시험 준비를 위한 AI 어시스턴트

