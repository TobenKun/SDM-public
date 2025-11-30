"""
Constants used throughout the application
"""

# AI Generation Constants
AI_GENERATED_YEAR = 3000  # AI 생성 문제는 3000년으로 고정
DEFAULT_EXAM_PERIOD = "정시"
MAX_AI_TOKENS = 2048
AI_MODEL_NAME = "claude-3-5-sonnet-20241022"

# Rate Limiting Constants
SUBJECT_LIST_RATE_LIMIT = "300/hour"
SUBJECT_DETAIL_RATE_LIMIT = "100/hour"
AI_GENERATION_RATE_LIMIT = "5/hour"

# API Response Messages
RATE_LIMIT_MESSAGE = {
    "error": "요청 한도를 초과했습니다. 잠시 후 다시 시도해주세요.",
    "message": "Rate limit exceeded. Please try again later.",
    "retry_after": 3600,  # 1 hour in seconds
}

TOPIC_GENERATION_ERROR = "Failed to generate topic. Please try again."
VALIDATION_ERROR_SCHOOL_DEPARTMENT = "Invalid school or department combination"

# Database Constants
MAX_KEYWORD_LENGTH = 50
MAX_TITLE_LENGTH = 200
DEFAULT_YEAR = 2024

# Reference Data Limits
MAX_REFERENCE_SUBJECTS = 5
MAX_REFERENCE_CONTENT_LENGTH = 200
MAX_REFERENCE_CONDITIONS_LENGTH = 100

# Exam Period Choices
EXAM_PERIOD_CHOICES = [
    ("정시", "정시"),
    ("수시", "수시"),
    ("편입", "편입"),
    ("기타", "기타"),
]

# Color codes for terminal output
TERMINAL_COLORS = {
    "HEADER": "\033[95m",
    "BLUE": "\033[94m",
    "CYAN": "\033[96m",
    "GREEN": "\033[92m",
    "YELLOW": "\033[93m",
    "BOLD": "\033[1m",
    "UNDERLINE": "\033[4m",
    "END": "\033[0m",
}
