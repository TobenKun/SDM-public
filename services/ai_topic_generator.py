"""
AI 기반 미술 실기 주제 생성 서비스

포트폴리오 버전: 실제 API 연동 로직은 제거되고 구조와 알고리즘만 보여줍니다.
실제 서비스에서는 Anthropic Claude 3.5 Sonnet API를 사용합니다.
"""

import json
import logging
import os
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class TopicGeneratorService:
    """
    AI 기반 미술 실기 주제 생성 서비스

    실제 프로덕션에서는 Claude 3.5 Sonnet을 사용하여
    기출문제 컨텍스트 기반의 맞춤형 실기 주제를 생성합니다.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        초기화 함수

        Args:
            api_key: Anthropic API 키 (실제 환경에서는 환경변수에서 로드)
        """
        # 실제 프로덕션 코드에서는 아래와 같이 구현:
        #
        # if not api_key:
        #     api_key = os.getenv('ANTHROPIC_API_KEY')
        # if not api_key:
        #     raise ValueError("ANTHROPIC_API_KEY is required")
        #
        # from anthropic import Anthropic
        # self.client = Anthropic(api_key=api_key)

        # 포트폴리오 버전: API 클라이언트 없이 구조만 시연
        self.api_key = api_key or "demo-api-key"
        self.model = "claude-3-5-sonnet-latest"

    def generate_topic(
        self,
        school_name: str,
        department_name: str,
        keywords: Optional[List[str]] = None,
        reference_subjects: Optional[List[Dict]] = None,
    ) -> Dict:
        """
        AI 기반 실기 주제 생성

        Args:
            school_name: 대학교 이름 (예: "서울대학교")
            department_name: 학과 이름 (예: "디자인과", "서양화과", "동양화과")
            keywords: 포함할 키워드 목록 (선택사항)
            reference_subjects: 참고할 기출문제 목록 (선택사항)

        Returns:
            Dict: 생성된 주제 정보
            {
                "title": "주제 제목",
                "context": "문제 배경 설명",
                "problems": [{"number": 1, "type": "실기", "content": "내용", "conditions": []}],
                "general_info": {"evaluation_criteria": [], "notes": []},
                "keywords": ["키워드1", "키워드2"],
                "year": 3000,
                "exam_period": "정시"
            }
        """
        try:
            # 1. 프롬프트 구축 (실제 프로덕션 로직)
            prompt = self._build_prompt(
                school_name, department_name, keywords, reference_subjects
            )

            # 2. AI API 호출 (포트폴리오 버전에서는 시뮬레이션)
            response_content = self._simulate_ai_response(
                school_name, department_name, keywords
            )

            # 3. 응답 파싱 및 구조화 (실제 프로덕션 로직)
            return self._parse_response(response_content)

        except Exception as e:
            logger.error(f"Error generating topic: {str(e)}")
            raise

    def _build_prompt(
        self,
        school_name: str,
        department_name: str,
        keywords: Optional[List[str]] = None,
        reference_subjects: Optional[List[Dict]] = None,
    ) -> str:
        """
        Claude API용 프롬프트 구축

        기출문제 컨텍스트와 키워드를 활용하여
        학교/학과별 맞춤형 프롬프트를 생성합니다.
        """
        prompt = f"""당신은 {school_name} {department_name}의 실기 시험 출제를 담당하는 교수입니다.

과제: {department_name} 실기 시험 주제 1개를 생성해주세요.

요구사항:
- 학교: {school_name}
- 학과: {department_name}"""

        if keywords:
            prompt += f"\n- 포함할 키워드: {', '.join(keywords)}"

        if reference_subjects:
            prompt += "\n\n참고할 기출문제 예시:"
            for i, subject in enumerate(reference_subjects[:3], 1):
                prompt += (
                    f"\n\n예시 {i} ({subject.get('year', '')}년 "
                    f"{subject.get('exam_period', '')}):"
                )
                prompt += f"\n제목: {subject.get('title', '')}"
                prompt += f"\n내용: {subject.get('content', '')[:200]}..."
                if subject.get("conditions"):
                    prompt += f"\n조건: {subject.get('conditions', '')[:100]}..."

        prompt += """

출력 형식 (JSON):
{
  "title": "시험 주제 제목",
  "context": "문제의 배경 설명이나 지문 (선택사항)",
  "problems": [
    {
      "number": 1,
      "type": "연필소묘/수묵채색화/기초디자인 등",
      "content": "구체적인 문제 내용과 요구사항",
      "conditions": ["조건1", "조건2"]
    }
  ],
  "general_info": {
    "evaluation_criteria": ["평가기준1", "평가기준2"],
    "notes": ["주의사항1", "주의사항2"]
  },
  "keywords": ["키워드1", "키워드2", "키워드3"],
  "year": 3000,
  "exam_period": "정시"
}

주의사항:
1. 기출문제와 유사하지만 독창적인 주제를 만들어주세요
2. 해당 학과의 특성에 맞게 작성해주세요
3. 구체적이고 명확한 지시사항을 포함해주세요
4. JSON 형식을 정확히 지켜주세요
5. problems 배열에는 1-2개의 문제를 포함해주세요"""

        return prompt

    def _simulate_ai_response(
        self,
        school_name: str,
        department_name: str,
        keywords: Optional[List[str]] = None,
    ) -> str:
        """
        포트폴리오용 AI 응답 시뮬레이션

        실제 프로덕션에서는 Claude API를 호출하지만,
        여기서는 학과별 특성에 맞는 샘플 응답을 생성합니다.
        """
        sample_keywords = keywords or ["창의성", "표현력", "구성력"]

        if "디자인" in department_name:
            sample_response = {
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
                            "오브제의 기본 형태는 유지하되 재해석 허용",
                        ],
                    }
                ],
                "general_info": {
                    "evaluation_criteria": [
                        "창의적 아이디어 전개",
                        "조형적 완성도",
                        "공간감 표현 능력",
                    ],
                    "notes": [
                        "시험 시간: 4시간",
                        "재료: 연필, 지우개만 사용 가능",
                        "구상 시간을 충분히 가져야 함",
                    ],
                },
                "keywords": sample_keywords + ["공간", "재해석", "오브제"],
                "year": 3000,
                "exam_period": "정시",
            }
        elif "서양화" in department_name:
            sample_response = {
                "title": "빛과 그림자를 통한 감정 표현",
                "context": "인간의 감정은 빛과 그림자의 대비를 통해 더욱 강렬하게 표현될 수 있습니다.",
                "problems": [
                    {
                        "number": 1,
                        "type": "연필소묘",
                        "content": "주어진 정물을 대상으로 특정 감정(기쁨, 슬픔, 분노 중 선택)을 빛과 그림자를 활용하여 표현하세요.",
                        "conditions": [
                            "켄트지 4절 사용",
                            "연필 표현 (4B-6B 권장)",
                            "감정 표현을 위한 조명 재해석 허용",
                        ],
                    }
                ],
                "general_info": {
                    "evaluation_criteria": [
                        "감정 표현의 독창성",
                        "빛과 그림자 처리 능력",
                        "데생 기초 실력",
                    ],
                    "notes": [
                        "시험 시간: 5시간",
                        "정물 배치 변경 불가",
                        "감정 선택은 답안지에 명기",
                    ],
                },
                "keywords": sample_keywords + ["빛", "그림자", "감정"],
                "year": 3000,
                "exam_period": "정시",
            }
        else:  # 동양화과
            sample_response = {
                "title": "전통과 현대의 조화 - 사계절 표현",
                "context": "전통 동양화의 사계절 표현법을 현대적 시각으로 재해석하여 새로운 조형언어를 모색합니다.",
                "problems": [
                    {
                        "number": 1,
                        "type": "수묵채색화",
                        "content": "사계절 중 하나를 선택하여 전통 기법과 현대적 표현을 조화시킨 작품을 제작하세요.",
                        "conditions": [
                            "화선지 반절 사용",
                            "수묵과 채색 병행 사용",
                            "전통 소재와 현대적 해석의 융합",
                        ],
                    }
                ],
                "general_info": {
                    "evaluation_criteria": [
                        "전통 기법의 이해도",
                        "현대적 해석의 참신함",
                        "먹과 색의 조화",
                    ],
                    "notes": [
                        "시험 시간: 4시간",
                        "계절 선택은 답안지에 명기",
                        "농담 조절에 특히 주의",
                    ],
                },
                "keywords": sample_keywords + ["전통", "사계절", "조화"],
                "year": 3000,
                "exam_period": "정시",
            }

        return json.dumps(sample_response, ensure_ascii=False, indent=2)

    def _parse_response(self, response: str) -> Dict:
        """
        AI 응답 파싱 및 구조화

        Claude의 JSON 응답을 파싱하고, 실패시 수동 파싱을 시도합니다.
        실제 프로덕션에서는 다양한 응답 형태에 대한 robust한 처리가 필요합니다.
        """
        try:
            # JSON 파싱 시도
            json_start = response.find("{")
            json_end = response.rfind("}") + 1

            if json_start != -1 and json_end > json_start:
                json_str = response[json_start:json_end]
                parsed = json.loads(json_str)

                return {
                    "title": parsed.get("title", ""),
                    "context": parsed.get("context"),
                    "problems": parsed.get("problems", []),
                    "general_info": parsed.get("general_info", {}),
                    "keywords": parsed.get("keywords", []),
                    "year": parsed.get("year", 3000),
                    "exam_period": parsed.get("exam_period", "정시"),
                }
            else:
                # JSON이 없으면 수동 파싱
                return self._manual_parse(response)

        except json.JSONDecodeError:
            return self._manual_parse(response)

    def _manual_parse(self, response: str) -> Dict:
        """
        JSON 파싱 실패시 텍스트 수동 파싱

        AI가 JSON 형식을 정확히 지키지 않은 경우의 fallback 로직입니다.
        """
        lines = response.strip().split("\n")
        result = {
            "title": "",
            "context": None,
            "problems": [],
            "general_info": {},
            "keywords": [],
            "year": 3000,
            "exam_period": "정시",
        }

        current_section = None
        content_lines = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if "제목:" in line or "title:" in line.lower():
                current_section = "title"
                result["title"] = line.split(":", 1)[1].strip()
            elif "내용:" in line or "content:" in line.lower():
                current_section = "content"
                content_lines = []
                content_part = line.split(":", 1)[1].strip()
                if content_part:
                    content_lines.append(content_part)
            elif "조건:" in line or "condition" in line.lower():
                if current_section == "content":
                    # 기존 content를 problems로 변환
                    if content_lines:
                        result["problems"] = [
                            {
                                "number": 1,
                                "type": "실기",
                                "content": "\n".join(content_lines),
                                "conditions": [],
                            }
                        ]
                current_section = "conditions"
                content_lines = []
                condition_part = line.split(":", 1)[1].strip()
                if condition_part:
                    content_lines.append(condition_part)
            elif "키워드:" in line or "keyword" in line.lower():
                if current_section == "conditions":
                    # 조건을 첫 번째 문제나 general_info에 추가
                    if result["problems"]:
                        result["problems"][0]["conditions"] = content_lines
                    else:
                        result["general_info"]["notes"] = content_lines
                current_section = "keywords"
                keywords_text = line.split(":", 1)[1].strip()
                result["keywords"] = [k.strip() for k in keywords_text.split(",")]
            else:
                if current_section in ["content", "conditions"]:
                    content_lines.append(line)

        # 마지막 섹션 처리
        if current_section == "content" and content_lines:
            result["problems"] = [
                {
                    "number": 1,
                    "type": "실기",
                    "content": "\n".join(content_lines),
                    "conditions": [],
                }
            ]
        elif current_section == "conditions" and content_lines:
            if result["problems"]:
                result["problems"][0]["conditions"] = content_lines
            else:
                result["general_info"]["notes"] = content_lines

        return result


def demo_usage():
    """
    포트폴리오용 사용 예시 함수
    """
    from services.formatters import format_topic_output

    service = TopicGeneratorService()

    result = service.generate_topic(
        school_name="서울대학교",
        department_name="디자인과",
        keywords=["변화", "입체표현"],
    )

    # 포맷된 출력 (실제 서비스에서 사용되는 형태)
    formatted_output = format_topic_output(result, "서울대학교", "디자인과")
    print(formatted_output)

    return result


if __name__ == "__main__":
    # 포트폴리오 데모 실행
    demo_usage()
