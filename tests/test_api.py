from unittest.mock import patch

from django.test import Client, TestCase
from django.urls import reverse


class HealthViewsTest(TestCase):

    def setUp(self):
        self.client = Client()

    def test_health_check_basic(self):
        """Test basic health check endpoint"""
        response = self.client.get("/health/")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("timestamp", data)
        self.assertIn("version", data)

    def test_health_check_detailed(self):
        """Test detailed health check endpoint"""
        response = self.client.get("/health/detailed/")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("database", data["checks"])
        self.assertIn("ai_service", data["checks"])
        self.assertIn("timestamp", data)

    @patch("topics.health_views.connection")
    def test_database_check_success(self, mock_connection):
        """Test database health check success"""
        mock_cursor = mock_connection.cursor.return_value.__enter__.return_value
        mock_cursor.execute.return_value = None

        response = self.client.get("/health/detailed/")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["checks"]["database"]["status"], "healthy")

    @patch("topics.health_views.connection")
    def test_database_check_failure(self, mock_connection):
        """Test database health check failure"""
        mock_connection.cursor.side_effect = Exception("Database error")

        response = self.client.get("/health/detailed/")

        self.assertEqual(response.status_code, 503)
        data = response.json()
        self.assertEqual(data["status"], "unhealthy")
        self.assertEqual(data["checks"]["database"]["status"], "unhealthy")

    @patch("anthropic.Anthropic")
    def test_ai_service_check_success(self, mock_anthropic):
        """Test AI service health check success"""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            response = self.client.get("/health/detailed/")

            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["checks"]["ai_service"]["status"], "healthy")

    def test_ai_service_check_no_key(self):
        """Test AI service health check without API key"""
        with patch.dict("os.environ", {}, clear=True):
            response = self.client.get("/health/detailed/")

            data = response.json()
            self.assertEqual(data["checks"]["ai_service"]["status"], "unhealthy")
            self.assertIn(
                "API key not configured",
                data["checks"]["ai_service"]["message"],
            )

    @patch("anthropic.Anthropic")
    def test_ai_service_check_failure(self, mock_anthropic):
        """Test AI service health check failure"""
        mock_anthropic.side_effect = Exception("AI service error")

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            response = self.client.get("/health/detailed/")

            data = response.json()
            self.assertEqual(data["checks"]["ai_service"]["status"], "unhealthy")
            self.assertIn("AI service error", data["checks"]["ai_service"]["message"])

    def test_health_endpoints_in_urls(self):
        """Test that health endpoints are accessible"""
        # Basic health check
        url = reverse("health")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        # Detailed health check
        url = reverse("health-detailed")
        response = self.client.get(url)
        self.assertIn(
            response.status_code, [200, 503]
        )  # Could be unhealthy in test env
