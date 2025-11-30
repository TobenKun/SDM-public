# API Documentation (Portfolio)

> **포트폴리오 노트**: 이 문서는 실제 구현된 API 설계 구조를 보여주는 포트폴리오입니다.  
> 실행보다는 **API 설계 패턴, 데이터 구조, 에러 처리 전략**에 중점을 두어 검토해주세요.

## Base URL (실제 구현 시)

- **Development**: `http://localhost:8000`
- **Production**: `https://your-domain.com`
- **Portfolio**: 이 프로젝트는 API 설계 시연용입니다

## Authentication

현재 버전에서는 인증이 필요하지 않습니다. 향후 JWT 토큰 기반 인증이 추가될 예정입니다.

## Rate Limiting

- **Session 기반**: 세션당 분당 60회 요청 제한
- **AI 생성**: 세션당 시간당 10회 생성 제한
- **헤더**: `X-RateLimit-Remaining`, `X-RateLimit-Reset` 반환

## Response Format

모든 API 응답은 JSON 형태이며, 다음 구조를 따릅니다:

### Success Response

```json
{
  "data": { ... },
  "meta": {
    "count": 10,
    "next": "http://localhost:8000/api/subjects/?page=2",
    "previous": null
  }
}
```

### Error Response

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data",
    "details": {
      "school_id": ["This field is required."]
    }
  }
}
```

## Endpoints

### 1. Schools

#### GET /api/schools/

학교 목록을 조회합니다.

**Parameters:**

- None

**Response Example:**

```json
{
  "data": [
    {
      "id": 1,
      "name": "Example University",
      "department_count": 3,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ],
  "meta": {
    "count": 1
  }
}
```

#### GET /api/schools/{id}/

특정 학교의 상세 정보를 조회합니다.

**Parameters:**

- `id` (integer): 학교 ID

**Response Example:**

```json
{
  "data": {
    "id": 1,
    "name": "Example University",
    "departments": [
      {
        "id": 1,
        "name": "디자인과"
      },
      {
        "id": 2,
        "name": "서양화과"
      }
    ],
    "created_at": "2024-01-01T00:00:00Z"
  }
}
```

### 2. Departments

#### GET /api/schools/{school_id}/departments/

특정 학교의 학과 목록을 조회합니다.

**Parameters:**

- `school_id` (integer): 학교 ID

**Response Example:**

```json
{
  "data": [
    {
      "id": 1,
      "name": "디자인과",
      "school_name": "Example University",
      "subject_count": 5
    },
    {
      "id": 2,
      "name": "서양화과",
      "school_name": "Example University",
      "subject_count": 3
    }
  ]
}
```

### 3. Subjects

#### GET /api/subjects/

실기 문제 목록을 조회합니다. 다양한 필터링 옵션을 지원합니다.

**Parameters:**

- `school_id` (integer, optional): 학교 ID로 필터링
- `department_id` (integer, optional): 학과 ID로 필터링
- `year` (integer, optional): 출제 연도로 필터링
- `exam_period` (string, optional): 시험 기간으로 필터링 (`정시`, `수시`)
- `is_ai_generated` (boolean, optional): AI 생성 여부로 필터링
- `page` (integer, optional): 페이지 번호 (기본값: 1)
- `page_size` (integer, optional): 페이지당 항목 수 (기본값: 20)

**Example Requests:**

```bash
# 모든 문제 조회
GET /api/subjects/

# 특정 학교의 디자인과 문제만 조회
GET /api/subjects/?school_id=1&department_id=1

# AI 생성 문제만 조회
GET /api/subjects/?is_ai_generated=true

# 2024년 정시 문제 조회
GET /api/subjects/?year=2024&exam_period=정시
```

**Response Example:**

```json
{
  "data": [
    {
      "id": 1,
      "title": "[샘플] 빛과 공간의 조화",
      "year": 2024,
      "exam_period": "정시",
      "school_name": "Example University",
      "department_name": "디자인과",
      "keywords": ["빛", "공간", "조화", "기하학"],
      "is_ai_generated": false,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ],
  "meta": {
    "count": 1,
    "next": null,
    "previous": null
  }
}
```

#### GET /api/subjects/{id}/

특정 실기 문제의 상세 정보를 조회합니다.

**Parameters:**

- `id` (integer): 문제 ID

**Response Example:**

```json
{
  "data": {
    "id": 1,
    "title": "[샘플] 빛과 공간의 조화",
    "context": "현대 도시 공간에서 빛이 만들어내는 다양한 형태와 그림자를 관찰해보세요.",
    "problems": [
      {
        "number": 1,
        "type": "기초디자인",
        "content": "주어진 기하학적 형태 3개를 활용하여 빛의 변화를 표현하는 디자인을 창작하세요.",
        "conditions": [
          "A3 용지 사용",
          "흑백 표현 (명도 대비 활용)",
          "기본 형태는 유지하되 변형 허용"
        ]
      }
    ],
    "general_info": {
      "evaluation_criteria": [
        "창의적 아이디어 전개",
        "조형적 완성도",
        "빛과 공간의 표현력"
      ],
      "notes": [
        "시험 시간: 4시간",
        "재료: 연필, 지우개만 사용",
        "구상 시간을 충분히 가질 것"
      ]
    },
    "year": 2024,
    "exam_period": "정시",
    "school_name": "Example University",
    "department_name": "디자인과",
    "keywords": ["빛", "공간", "조화", "기하학"],
    "is_ai_generated": false,
    "created_at": "2024-01-01T00:00:00Z"
  }
}
```

### 4. AI Topic Generation

#### POST /api/topics/generate/

AI를 활용하여 새로운 실기 문제를 생성합니다.

**Request Body:**

```json
{
  "school_id": 1,
  "department_id": 1,
  "keywords": ["창의성", "공간감", "색채"]
}
```

**Parameters:**

- `school_id` (integer, required): 학교 ID
- `department_id` (integer, required): 학과 ID
- `keywords` (array, optional): 포함할 키워드 목록 (최대 5개)

**Response Example:**

```json
{
  "data": {
    "id": 101,
    "title": "일상 오브제의 재해석을 통한 공간 디자인",
    "context": "현대인의 라이프스타일이 변화함에 따라 일상에서 사용하는 오브제들의 의미와 기능도 변화하고 있습니다.",
    "problems": [
      {
        "number": 1,
        "type": "기초디자인",
        "content": "주어진 일상 오브제 3개를 활용하여 새로운 공간 개념을 제시하는 디자인을 창작하세요.",
        "conditions": [
          "A3 용지 1장 사용",
          "흑백 표현 (명도 대비 활용)",
          "오브제의 기본 형태는 유지하되 재해석 허용"
        ]
      }
    ],
    "general_info": {
      "evaluation_criteria": [
        "창의적 아이디어 전개",
        "조형적 완성도",
        "공간감 표현 능력"
      ],
      "notes": [
        "시험 시간: 4시간",
        "재료: 연필, 지우개만 사용 가능",
        "구상 시간을 충분히 가져야 함"
      ]
    },
    "year": 3000,
    "exam_period": "정시",
    "school_name": "Example University",
    "department_name": "디자인과",
    "keywords": ["창의성", "공간감", "오브제", "재해석"],
    "is_ai_generated": true,
    "created_at": "2024-01-01T12:00:00Z"
  }
}
```

**Error Examples:**

```json
// 잘못된 학교 ID
{
  "error": {
    "code": "NOT_FOUND",
    "message": "School not found",
    "details": {}
  }
}

// Rate limit 초과
{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Topic generation limit exceeded. Try again in 60 minutes.",
    "details": {
      "retry_after": 3600
    }
  }
}

// AI 서비스 오류
{
  "error": {
    "code": "AI_SERVICE_ERROR",
    "message": "AI service temporarily unavailable",
    "details": {}
  }
}
```

### 5. Health Checks

#### GET /health/

기본적인 API 상태를 확인합니다.

**Response Example:**

```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "version": "1.0.0"
}
```

#### GET /health/detailed/

상세한 시스템 상태를 확인합니다.

**Response Example:**

```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "version": "1.0.0",
  "components": {
    "database": {
      "status": "healthy",
      "response_time_ms": 15
    },
    "ai_service": {
      "status": "healthy",
      "response_time_ms": 250
    }
  },
  "stats": {
    "total_schools": 1,
    "total_departments": 3,
    "total_subjects": 10,
    "ai_generated_subjects": 3
  }
}
```

## Error Codes

### HTTP Status Codes

- `200` - OK: 요청 성공
- `201` - Created: 리소스 생성 성공
- `400` - Bad Request: 잘못된 요청 파라미터
- `404` - Not Found: 리소스를 찾을 수 없음
- `429` - Too Many Requests: Rate limit 초과
- `500` - Internal Server Error: 서버 내부 오류

### Custom Error Codes

- `VALIDATION_ERROR` - 입력 데이터 검증 실패
- `NOT_FOUND` - 요청한 리소스가 존재하지 않음
- `RATE_LIMIT_EXCEEDED` - API 호출 한도 초과
- `AI_SERVICE_ERROR` - AI 서비스 오류
- `DATABASE_ERROR` - 데이터베이스 연결 오류

## API 사용법

### 주요 엔드포인트 패턴

- **학교 관리**: `GET /api/schools/` - 학교 목록 조회
- **학과 관리**: `GET /api/schools/{id}/departments/` - 학교별 학과 목록
- **실기 문제**: `GET /api/subjects/` - 문제 목록 (필터링 지원)
- **AI 생성**: `POST /api/topics/generate/` - AI 기반 주제 생성

### 필터링 지원

문제 목록 조회 시 다음 파라미터로 필터링 가능:
- `school_id`, `department_id`, `year`, `exam_period`, `is_ai_generated`

완전한 API 명세는 **[OpenAPI Schema](api-schema.yaml)**를 참조하세요.

## Pagination

모든 목록 조회 API는 페이지네이션을 지원합니다.

**Parameters:**

- `page`: 페이지 번호 (기본값: 1)
- `page_size`: 페이지당 항목 수 (기본값: 20, 최대값: 100)

**Response Meta:**

```json
{
  "meta": {
    "count": 50,
    "next": "http://localhost:8000/api/subjects/?page=3",
    "previous": "http://localhost:8000/api/subjects/?page=1"
  }
}
```

## 자동화된 API 문서 생성 구조

실제 구현에서는 drf-spectacular를 활용한 자동 문서화 시스템을 구축했습니다:

### 구현된 문서화 기능들

```python
# config/base_settings.py - 문서 자동 생성 설정
SPECTACULAR_SETTINGS = {
    'TITLE': 'Art Exam Topic Generator API',
    'DESCRIPTION': 'AI 기반 미술대학 입시 실기 주제 생성 서비스',
    'VERSION': '1.0.0',
    'COMPONENT_SPLIT_REQUEST': True,
    'SWAGGER_UI_SETTINGS': {
        'deepLinking': True,
        'persistAuthorization': True,
    }
}
```

### API 문서화 구조

- **Swagger UI**: 인터랙티브 API 테스트 인터페이스
- **ReDoc**: 깔끔한 읽기 전용 API 문서
- **OpenAPI Schema**: 기계 읽기 가능한 API 스펙 (JSON/YAML)

### API 문서 자동 생성 패턴

```python
# api/serializers.py - 문서화를 위한 상세한 설명
class TopicGenerationRequestSerializer(serializers.Serializer):
    school_id = serializers.IntegerField(
        help_text="생성할 주제의 대상 학교 ID"
    )
    department_id = serializers.IntegerField(
        help_text="생성할 주제의 대상 학과 ID"
    )
    keywords = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        help_text="포함할 키워드 목록 (최대 5개)"
    )
```

이러한 구조로 API 변경사항이 자동으로 문서에 반영되어 항상 최신 상태를 유지합니다.

