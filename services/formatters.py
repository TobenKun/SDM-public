"""
Formatting utilities for AI-generated topics
"""

from typing import Dict


class TopicFormatter:
    """Handles formatting of AI-generated topics for different outputs"""

    # Terminal color codes
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    END = "\033[0m"

    def __init__(self):
        self.output = []

    def format_for_terminal(
        self, topic_data: Dict, school_name: str, department_name: str
    ) -> str:
        """Format topic data for beautiful terminal output"""
        self.output = []

        self._add_header()
        self._add_basic_info(topic_data, school_name, department_name)
        self._add_title(topic_data)
        self._add_context(topic_data)
        self._add_problems(topic_data)
        self._add_general_info(topic_data)
        self._add_keywords(topic_data)
        self._add_footer()

        return "\n".join(self.output)

    def _add_header(self):
        """Add formatted header"""
        self.output.extend(
            [
                f"\n{self.HEADER}{self.BOLD}{'=' * 80}{self.END}",
                f"{self.HEADER}{self.BOLD}🎨 AI 생성 미술 실기 주제{self.END}",
                f"{self.HEADER}{self.BOLD}{'=' * 80}{self.END}\n",
            ]
        )

    def _add_basic_info(self, topic_data: Dict, school_name: str, department_name: str):
        """Add school and department information"""
        self.output.extend(
            [
                f"{self.BLUE}{self.BOLD}🏫 학교:{self.END} {school_name}",
                f"{self.BLUE}{self.BOLD}🎓 학과:{self.END} {department_name}",
                f"{self.BLUE}{self.BOLD}📅 연도:{self.END} {topic_data.get('year', 3000)}",
                f"{self.BLUE}{self.BOLD}📝 시험:{self.END} "
                f"{topic_data.get('exam_period', '정시')}",
                "",
            ]
        )

    def _add_title(self, topic_data: Dict):
        """Add formatted title"""
        self.output.extend(
            [
                f"{self.CYAN}{self.BOLD}{self.UNDERLINE}📋 주제 제목{self.END}",
                f"{self.GREEN}{topic_data.get('title', 'N/A')}{self.END}",
                "",
            ]
        )

    def _add_context(self, topic_data: Dict):
        """Add context section if available"""
        if topic_data.get("context"):
            self.output.extend(
                [
                    f"{self.CYAN}{self.BOLD}{self.UNDERLINE}📄 배경/지문{self.END}",
                    f"{topic_data.get('context')}",
                    "",
                ]
            )

    def _add_problems(self, topic_data: Dict):
        """Add problems section"""
        self.output.append(
            f"{self.CYAN}{self.BOLD}{self.UNDERLINE}📖 문제 내용{self.END}"
        )

        problems = topic_data.get("problems", [])
        if problems:
            for problem in problems:
                self.output.append(
                    f"{self.GREEN}▶ {problem.get('number', '1')}. "
                    f"{problem.get('type', '실기')}{self.END}"
                )
                self.output.append(f"  {problem.get('content', 'N/A')}")

                if problem.get("conditions"):
                    self.output.append("  " + self.YELLOW + "조건:" + self.END)
                    for condition in problem["conditions"]:
                        self.output.append(f"    • {condition}")
                self.output.append("")
        else:
            self.output.extend(["  문제 정보 없음", ""])

    def _add_general_info(self, topic_data: Dict):
        """Add general information section"""
        general_info = topic_data.get("general_info", {})
        if general_info:
            self.output.append(
                f"{self.CYAN}{self.BOLD}{self.UNDERLINE}⚙️ 일반 정보{self.END}"
            )

            if general_info.get("evaluation_criteria"):
                self.output.append(f"  {self.YELLOW}평가 기준:{self.END}")
                for criteria in general_info["evaluation_criteria"]:
                    self.output.append(f"    • {criteria}")

            if general_info.get("notes"):
                self.output.append(f"  {self.YELLOW}주의사항:{self.END}")
                for note in general_info["notes"]:
                    self.output.append(f"    • {note}")
            self.output.append("")

    def _add_keywords(self, topic_data: Dict):
        """Add keywords section"""
        self.output.append(f"{self.CYAN}{self.BOLD}{self.UNDERLINE}🏷️ 키워드{self.END}")

        keywords = topic_data.get("keywords", [])
        if keywords:
            keyword_str = " • ".join(
                [f"{self.YELLOW}{kw}{self.END}" for kw in keywords]
            )
            self.output.append(f"  {keyword_str}")
        else:
            self.output.append(f"  {self.YELLOW}키워드 없음{self.END}")

    def _add_footer(self):
        """Add formatted footer"""
        self.output.extend(
            [
                f"\n{self.HEADER}{self.BOLD}{'=' * 80}{self.END}",
                f"{self.GREEN}{self.BOLD}✅ AI 주제 생성 완료!{self.END}",
                f"{self.HEADER}{self.BOLD}{'=' * 80}{self.END}\n",
            ]
        )

    def format_for_json(self, topic_data: Dict) -> Dict:
        """Format topic data for JSON API response"""
        return {
            "title": topic_data.get("title", ""),
            "context": topic_data.get("context"),
            "problems": topic_data.get("problems", []),
            "general_info": topic_data.get("general_info", {}),
            "keywords": topic_data.get("keywords", []),
            "year": topic_data.get("year", 3000),
            "exam_period": topic_data.get("exam_period", "정시"),
        }


def format_topic_output(
    topic_data: Dict, school_name: str, department_name: str
) -> str:
    """
    Legacy function for backward compatibility
    Format topic data for beautiful terminal output
    """
    formatter = TopicFormatter()
    return formatter.format_for_terminal(topic_data, school_name, department_name)
