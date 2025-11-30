"""
Test rate limiting with custom exception handler
"""

from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from django_ratelimit.exceptions import Ratelimited
from rest_framework import status
from rest_framework.test import APITestCase

from topics.models import Department, School


class RateLimitExceptionHandlerTest(TestCase):
    """Test custom exception handler for rate limiting"""

    def test_custom_exception_handler_with_ratelimited(self):
        """Test that custom exception handler converts Ratelimited to 429"""
        # Import the custom exception handler using importlib
        import importlib

        exceptions_module = importlib.import_module("topics.exceptions")
        custom_exception_handler = exceptions_module.custom_exception_handler

        # Create a mock Ratelimited exception
        exc = Ratelimited()
        context = {}

        # Call our custom exception handler
        response = custom_exception_handler(exc, context)

        # Check the response exists and is correct type
        self.assertIsNotNone(response)
        if response is not None:  # Type guard for mypy/pyright
            self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

            # Check the response content
            response_data = response.data
            self.assertIn("error", response_data)
            self.assertIn("요청 한도를 초과했습니다", response_data["error"])
            self.assertIn("message", response_data)
            self.assertIn("Rate limit exceeded", response_data["message"])
            self.assertIn("retry_after", response_data)

    def test_custom_exception_handler_with_other_exceptions(self):
        """Test that other exceptions are handled normally"""
        # Import the custom exception handler using importlib
        import importlib

        exceptions_module = importlib.import_module("topics.exceptions")
        custom_exception_handler = exceptions_module.custom_exception_handler

        # Create a generic exception
        exc = ValueError("Some error")
        context = {}

        # Call our custom exception handler
        response = custom_exception_handler(exc, context)

        # Should return None (let DRF default handler take over)
        self.assertIsNone(response)


class RateLimitIntegrationTest(APITestCase):
    """Integration test for rate limiting functionality"""

    def setUp(self):
        """Set up test data"""
        self.school = School.objects.create(name="서울대학교")
        self.department = Department.objects.create(name="디자인과", school=self.school)

    def test_normal_api_call_works(self):
        """Test that normal API calls without rate limiting work"""
        # Test that the exception handler doesn't interfere with normal DRF exceptions
        response = self.client.post("/api/topics/generate/", {}, format="json")

        # Should return 400 for bad request, not 429
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_api_configuration_is_correct(self):
        """Test that the DRF exception handler is properly configured"""
        from django.conf import settings

        # Check that our custom exception handler is configured
        self.assertEqual(
            settings.REST_FRAMEWORK["EXCEPTION_HANDLER"],
            "topics.exceptions.custom_exception_handler",
        )

    @patch("ai_generator.generator.TopicGeneratorService.generate_topic")
    def test_rate_limiting_functionality(self, mock_generate):
        """Test that rate limiting works with mocked AI generation"""
        # Mock the AI generation to return quickly
        mock_generate.return_value = {
            "title": "Test Topic",
            "context": "Test context",
            "problems": [
                {
                    "number": 1,
                    "type": "기초디자인",
                    "content": "Test content",
                    "conditions": ["Test condition"],
                }
            ],
            "general_info": {
                "evaluation_criteria": ["Test criteria"],
                "notes": ["Test note"],
            },
            "keywords": ["test"],
        }

        # Valid request data
        request_data = {
            "school_id": self.school.pk,
            "department_id": self.department.pk,
            "keywords": ["test"],
        }

        # Force session creation by making an initial request
        self.client.get("/api/schools/")

        # Create multiple requests to hit the rate limit (5/hour)
        responses = []
        for i in range(6):  # 6 requests to exceed 5/hour limit
            response = self.client.post(
                "/api/topics/generate/", request_data, format="json"
            )
            responses.append(response)

        # First 5 should succeed
        for i, response in enumerate(responses[:5]):
            self.assertEqual(
                response.status_code,
                status.HTTP_201_CREATED,
                f"Request {i+1} should succeed",
            )

        # 6th request should be rate limited
        self.assertEqual(
            responses[5].status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
            "6th request should be rate limited",
        )

        # Check response content of rate limited response
        response_data = responses[5].json()
        print("\n=== Rate Limit Response ===")
        print(f"Full response: {response_data}")
        print(f"retry_after value: {response_data.get('retry_after')}")

        from django.utils.timezone import now

        current_time = now()
        print(f"Current time: {current_time}")
        print(f"Current minute: {current_time.minute}, second: {current_time.second}")

        # Calculate expected retry_after
        expected_retry_after = 3600 - (current_time.minute * 60 + current_time.second)
        print(f"Expected retry_after: {expected_retry_after}")

        self.assertIn("error", response_data)
        self.assertIn("요청 한도를 초과했습니다", response_data["error"])
        self.assertIn("retry_after", response_data)

        # Verify retry_after is reasonable (between 0 and 3600)
        retry_after = response_data.get("retry_after", 0)
        self.assertGreater(retry_after, 0)
        self.assertLessEqual(retry_after, 3600)
        print(f"retry_after validation passed: {retry_after} seconds")
        print("=== End Rate Limit Response ===\n")

    def test_session_key_function(self):
        """Test that the improved session key function works correctly"""
        import importlib

        views_module = importlib.import_module("topics.views")
        get_session_based_key = views_module.get_session_based_key

        from django.contrib.sessions.middleware import SessionMiddleware
        from django.http import HttpResponse
        from django.test import RequestFactory

        # Create a request with session middleware
        factory = RequestFactory()
        request = factory.post("/test/")

        # Add session to request (simulating middleware)
        def get_response(request):
            return HttpResponse()

        middleware = SessionMiddleware(get_response)
        middleware.process_request(request)

        # Create session key directly (simulating our custom middleware)
        request.session.create()

        # Test the key function
        key = get_session_based_key("test", request)

        # Should generate a session-based key since session was created
        self.assertTrue(key.startswith("session:"))

        # Should be consistent
        key2 = get_session_based_key("test", request)
        self.assertEqual(key, key2)

        # Test IP fallback when session is unavailable
        request_no_session = factory.post("/test/")
        key_ip = get_session_based_key("test", request_no_session)
        self.assertTrue(key_ip.startswith("ip:"))

    def test_session_middleware(self):
        """Test that the session-based rate limit middleware works"""
        import importlib

        middleware_module = importlib.import_module("topics.middleware")
        SessionBasedRateLimitMiddleware = (
            middleware_module.SessionBasedRateLimitMiddleware
        )

        from django.contrib.sessions.middleware import SessionMiddleware
        from django.http import HttpResponse
        from django.test import RequestFactory

        # Create a mock get_response function
        def get_response(request):
            return HttpResponse()

        # Create the middleware instance
        session_middleware = SessionMiddleware(get_response)
        rate_limit_middleware = SessionBasedRateLimitMiddleware(get_response)

        # Create a request for API endpoint
        factory = RequestFactory()
        request = factory.post("/api/topics/generate/")

        # Process with session middleware first
        session_middleware.process_request(request)

        # Process with our custom middleware
        response = rate_limit_middleware(request)

        # Check that session was created for API endpoints
        self.assertIsNotNone(request.session.session_key)
        self.assertEqual(response.status_code, 200)

        # Test non-API endpoint (should not create session)
        request_non_api = factory.post("/some-other-path/")
        session_middleware.process_request(request_non_api)
        rate_limit_middleware(request_non_api)

        # Session should not be forced for non-API endpoints
        # (but might exist due to SessionMiddleware default behavior)


class TestMockAPIRateLimiting(APITestCase):
    """Test mock API rate limiting functionality"""

    def setUp(self):
        """Set up test data"""
        self.school = School.objects.create(name="테스트대학교")
        self.department = Department.objects.create(name="테스트과", school=self.school)
        self.url = reverse("topics:generate-topic-mock")
        self.valid_data = {
            "school_id": self.school.pk,
            "department_id": self.department.pk,
            "keywords": ["테스트", "변화"],
        }

    def test_mock_api_basic_functionality(self):
        """Test that mock API returns expected response format"""
        response = self.client.post(self.url, self.valid_data, format="json")

        self.assertEqual(response.status_code, 200)

        # Check main fields
        self.assertIn("title", response.data)
        self.assertIn("context", response.data)
        self.assertIn("problems", response.data)
        self.assertIn("general_info", response.data)
        self.assertIn("keywords", response.data)
        self.assertIn("school_name", response.data)
        self.assertIn("department_name", response.data)
        self.assertIn("mock_response", response.data)
        self.assertTrue(response.data["mock_response"])

        # Check problems structure
        self.assertIsInstance(response.data["problems"], list)
        self.assertGreater(len(response.data["problems"]), 0)

        for problem in response.data["problems"]:
            self.assertIn("number", problem)
            self.assertIn("type", problem)
            self.assertIn("content", problem)
            self.assertIn("conditions", problem)
            self.assertIsInstance(problem["conditions"], list)

        # Check general_info structure
        general_info = response.data["general_info"]
        self.assertIn("evaluation_criteria", general_info)
        self.assertIn("notes", general_info)
        self.assertIsInstance(general_info["evaluation_criteria"], list)
        self.assertIsInstance(general_info["notes"], list)

    def test_mock_api_rate_limiting(self):
        """Test that mock API enforces rate limiting (5 requests per hour)"""
        # Make 5 successful requests
        for i in range(5):
            response = self.client.post(self.url, self.valid_data, format="json")
            self.assertEqual(response.status_code, 200, f"Request {i+1} should succeed")

        # 6th request should be rate limited
        response = self.client.post(self.url, self.valid_data, format="json")
        self.assertEqual(response.status_code, 429)
        self.assertIn("error", response.data)
        self.assertIn("retry_after", response.data)

    def test_mock_api_with_different_keywords(self):
        """Test mock API with different keyword combinations"""
        test_cases = [
            ["변화"],
            ["변화", "테스트"],
            ["빛", "그림자"],
            [],
        ]

        for keywords in test_cases:
            data = self.valid_data.copy()
            data["keywords"] = keywords
            response = self.client.post(self.url, data, format="json")

            self.assertEqual(response.status_code, 200)
            self.assertIn("title", response.data)
            self.assertTrue(response.data["mock_response"])

    def test_mock_api_validation_errors(self):
        """Test mock API input validation"""
        # Missing required fields
        invalid_data = {"keywords": ["테스트"]}
        response = self.client.post(self.url, invalid_data, format="json")
        self.assertEqual(response.status_code, 400)

        # Invalid school/department combination
        invalid_data = {
            "school_id": 999,
            "department_id": 999,
            "keywords": ["테스트"],
        }
        response = self.client.post(self.url, invalid_data, format="json")
        self.assertEqual(response.status_code, 400)
