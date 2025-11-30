"""
Custom middleware for session-based rate limiting
"""

import logging

logger = logging.getLogger(__name__)


class SessionBasedRateLimitMiddleware:
    """
    세션 기반 rate limiting을 위한 커스텀 미들웨어

    API 요청시 세션이 없으면 자동으로 생성하여
    rate limiting이 세션 기반으로 동작하도록 보장
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # API 엔드포인트에 대해서만 세션 강제 생성
        if request.path.startswith("/api/"):
            try:
                # 세션이 없거나 세션 키가 없으면 생성
                if hasattr(request, "session") and not request.session.session_key:
                    request.session.create()
                    logger.debug(f"Created session: {request.session.session_key}")
            except Exception as e:
                logger.warning(f"Failed to create session for rate limiting: {e}")

        response = self.get_response(request)
        return response
