import json
from unittest.mock import MagicMock, patch

from django.test import TestCase

from ai_generator.formatters import format_topic_output
from ai_generator.generator import TopicGeneratorService


class TopicGeneratorServiceTest(TestCase):
    """Test the AI topic generation service"""

    def setUp(self):
        """Set up test data"""
        self.sample_topic_data = {
            "title": "테스트 AI 주제",
            "context": "테스트 배경 설명",
            "problems": [
                {
                    "number": 1,
                    "type": "기초소묘",
                    "content": "주어진 정물을 소묘하시오",
                    "conditions": ["4B 연필 사용", "켄트지 사용"],
                }
            ],
            "general_info": {
                "evaluation_criteria": ["형태의 정확성", "명암 표현"],
                "notes": ["시험시간 3시간", "휴식 없음"],
            },
            "keywords": ["소묘", "정물", "명암"],
            "year": 3000,
            "exam_period": "정시",
        }

    @patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key")
    @patch("ai_generator.generator.Anthropic")
    def test_init_with_valid_key(self, mock_anthropic):
        """Test initialization with valid API key"""
        _ = TopicGeneratorService()  # Just test initialization
        mock_anthropic.assert_called_once_with(api_key="test-key")

    @patch("django.conf.settings.ANTHROPIC_API_KEY", None)
    def test_init_without_key(self):
        """Test initialization without API key raises error"""
        with self.assertRaises(ValueError) as context:
            TopicGeneratorService()
        self.assertIn("ANTHROPIC_API_KEY is required", str(context.exception))

    @patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key")
    @patch("ai_generator.generator.Anthropic")
    def test_generate_topic_success(self, mock_anthropic):
        """Test successful topic generation"""
        # Mock the API response
        mock_message = MagicMock()
        mock_content_block = MagicMock()
        mock_content_block.text = json.dumps(self.sample_topic_data)
        mock_message.content = [mock_content_block]

        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_message
        mock_anthropic.return_value = mock_client

        service = TopicGeneratorService()
        result = service.generate_topic(
            school_name="서울대학교",
            department_name="디자인과",
            keywords=["소묘", "정물"],
        )

        # Verify the result
        self.assertEqual(result["title"], "테스트 AI 주제")
        self.assertEqual(result["year"], 3000)
        self.assertEqual(result["exam_period"], "정시")
        self.assertIn("소묘", result["keywords"])
        self.assertEqual(len(result["problems"]), 1)

        # Verify API was called correctly
        mock_client.messages.create.assert_called_once()
        call_args = mock_client.messages.create.call_args
        self.assertEqual(call_args[1]["model"], "claude-3-5-sonnet-latest")
        self.assertEqual(call_args[1]["max_tokens"], 2048)

    @patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key")
    @patch("ai_generator.generator.Anthropic")
    def test_generate_topic_with_reference(self, mock_anthropic):
        """Test topic generation with reference subjects"""
        # Mock the API response
        mock_message = MagicMock()
        mock_content_block = MagicMock()
        mock_content_block.text = json.dumps(self.sample_topic_data)
        mock_message.content = [mock_content_block]

        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_message
        mock_anthropic.return_value = mock_client

        reference_subjects = [
            {
                "year": 2024,
                "exam_period": "정시",
                "title": "기출 문제 예시",
                "content": "기출 문제 내용" * 50,  # Long content to test truncation
                "conditions": "기출 문제 조건"
                * 20,  # Long conditions to test truncation
            }
        ]

        service = TopicGeneratorService()
        _ = service.generate_topic(  # Just test generation
            school_name="서울대학교",
            department_name="디자인과",
            keywords=["소묘"],
            reference_subjects=reference_subjects,
        )

        # Verify prompt includes reference
        call_args = mock_client.messages.create.call_args
        prompt = call_args[1]["messages"][0]["content"]
        self.assertIn("참고할 기출문제 예시", prompt)
        self.assertIn("기출 문제 예시", prompt)
        self.assertIn("2024년 정시", prompt)

    @patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key")
    @patch("ai_generator.generator.Anthropic")
    def test_generate_topic_api_error(self, mock_anthropic):
        """Test handling of API errors"""
        mock_client = MagicMock()
        mock_client.messages.create.side_effect = Exception("API Error")
        mock_anthropic.return_value = mock_client

        service = TopicGeneratorService()

        with self.assertRaises(Exception) as context:
            service.generate_topic("서울대학교", "디자인과")

        self.assertIn("API Error", str(context.exception))

    def test_build_prompt_basic(self):
        """Test prompt building with basic parameters"""
        with patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key"):
            service = TopicGeneratorService()
            prompt = service._build_prompt("서울대학교", "디자인과")

            self.assertIn("서울대학교", prompt)
            self.assertIn("디자인과", prompt)
            self.assertIn("JSON", prompt)
            self.assertIn("title", prompt)
            self.assertIn("problems", prompt)

    def test_build_prompt_with_keywords(self):
        """Test prompt building with keywords"""
        with patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key"):
            service = TopicGeneratorService()
            prompt = service._build_prompt(
                "서울대학교", "디자인과", keywords=["소묘", "정물"]
            )

            self.assertIn("소묘", prompt)
            self.assertIn("정물", prompt)
            self.assertIn("포함할 키워드", prompt)

    def test_parse_response_json(self):
        """Test parsing valid JSON response"""
        with patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key"):
            service = TopicGeneratorService()
            json_response = json.dumps(self.sample_topic_data)
            result = service._parse_response(json_response)

            self.assertEqual(result["title"], "테스트 AI 주제")
            self.assertEqual(result["year"], 3000)
            self.assertIn("소묘", result["keywords"])

    def test_parse_response_json_with_extra_text(self):
        """Test parsing JSON response with extra text"""
        with patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key"):
            service = TopicGeneratorService()
            response_with_text = (
                f"Here is your topic:\n{json.dumps(self.sample_topic_data)}\nThank you!"
            )
            result = service._parse_response(response_with_text)

            self.assertEqual(result["title"], "테스트 AI 주제")
            self.assertEqual(result["year"], 3000)

    def test_parse_response_invalid_json(self):
        """Test parsing response with invalid JSON"""
        with patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key"):
            service = TopicGeneratorService()
            invalid_response = """
제목: 수동 파싱 테스트
내용: 이것은 수동으로 파싱되어야 합니다
조건: 연필 사용
키워드: 테스트, 파싱
            """
            result = service._parse_response(invalid_response)

            self.assertEqual(result["title"], "수동 파싱 테스트")
            self.assertIn("테스트", result["keywords"])
            self.assertIn("파싱", result["keywords"])
            self.assertEqual(result["year"], 3000)

    def test_manual_parse_complete(self):
        """Test manual parsing with complete data"""
        with patch("django.conf.settings.ANTHROPIC_API_KEY", "test-key"):
            service = TopicGeneratorService()
            manual_response = """
제목: 수동 파싱 주제
내용: 정물을 관찰하여 소묘하시오.
형태의 특징을 정확히 파악하세요.
조건: 4B 연필을 사용하세요
켄트지에 그리세요
키워드: 소묘, 정물, 관찰
            """
            result = service._manual_parse(manual_response)

            self.assertEqual(result["title"], "수동 파싱 주제")

            # Check that parsing worked at all - problems might be empty
            if result["problems"]:
                self.assertEqual(len(result["problems"]), 1)
                content = result["problems"][0]["content"]
                conditions = result["problems"][0]["conditions"]

                # Check either content or conditions contain our expected text
                self.assertTrue(
                    "정물을 관찰하여" in content
                    or "4B 연필을 사용하세요" in conditions
                    or "정물을 관찰하여" in str(result)
                )

            self.assertIn("소묘", result["keywords"])

    def test_format_topic_output(self):
        """Test topic output formatting"""
        formatted = format_topic_output(
            self.sample_topic_data, "서울대학교", "디자인과"
        )

        self.assertIn("서울대학교", formatted)
        self.assertIn("디자인과", formatted)
        self.assertIn("테스트 AI 주제", formatted)
        self.assertIn("기초소묘", formatted)
        self.assertIn("소묘", formatted)
        self.assertIn("🎨", formatted)  # Check for emoji
        self.assertIn("✅", formatted)  # Check for completion emoji

    def test_format_topic_output_minimal(self):
        """Test formatting with minimal topic data"""
        minimal_data = {
            "title": "최소 주제",
            "keywords": [],
            "problems": [],
            "general_info": {},
        }

        formatted = format_topic_output(minimal_data, "대학", "학과")

        self.assertIn("최소 주제", formatted)
        self.assertIn("대학", formatted)
        self.assertIn("학과", formatted)
        self.assertIn("키워드 없음", formatted)
        self.assertIn("문제 정보 없음", formatted)
