from django.test import TestCase

from topics.models import Department, School, Subject


class SimpleManagementTest(TestCase):
    """Simple tests to improve coverage without complex command testing"""

    def test_model_str_methods(self):
        """Test model string representations"""
        school = School.objects.create(name="테스트대학교")
        self.assertEqual(str(school), "테스트대학교")

        department = Department.objects.create(name="테스트학과", school=school)
        self.assertEqual(str(department), "테스트대학교 - 테스트학과")

        subject = Subject.objects.create(
            title="테스트 주제",
            context="테스트 배경",
            problems=[
                {
                    "number": "1",
                    "type": "기초소묘",
                    "content": "정물을 소묘하시오",
                    "conditions": ["연필 4B-6B 사용", "켄트지 사용"],
                }
            ],
            general_info={"notes": ["시험시간 5시간"]},
            keywords=["소묘", "정물"],
            year=2024,
            exam_period="정시",
            school=school,
            department=department,
        )
        self.assertEqual(str(subject), "테스트 주제 (테스트대학교 2024년)")

    def test_model_field_validation(self):
        """Test model field constraints"""
        school = School.objects.create(name="테스트대학교")
        department = Department.objects.create(name="테스트학과", school=school)

        # Test exam_period choices
        subject = Subject.objects.create(
            title="테스트 주제",
            problems=[{"content": "문제 내용"}],
            year=2024,
            exam_period="정시",
            school=school,
            department=department,
        )
        self.assertEqual(subject.exam_period, "정시")

        # Test year field
        self.assertIsInstance(subject.year, int)
        self.assertGreater(subject.year, 2000)

        # Test that content property works
        self.assertIn("문제 내용", subject.content)

    def test_subject_ai_generated_field(self):
        """Test AI generated field"""
        school = School.objects.create(name="테스트대학교")
        department = Department.objects.create(name="테스트학과", school=school)

        # Test default value
        subject = Subject.objects.create(
            title="일반 주제",
            problems=[{"content": "일반 문제"}],
            year=2024,
            exam_period="정시",
            school=school,
            department=department,
        )
        self.assertFalse(subject.is_ai_generated)

        # Test AI generated subject
        ai_subject = Subject.objects.create(
            title="AI 주제",
            problems=[{"content": "AI 생성 문제"}],
            year=3000,
            exam_period="정시",
            school=school,
            department=department,
            is_ai_generated=True,
        )
        self.assertTrue(ai_subject.is_ai_generated)

    def test_department_school_relationship(self):
        """Test department-school relationship"""
        school = School.objects.create(name="테스트대학교")
        department = Department.objects.create(name="테스트학과", school=school)

        # Test reverse relationship
        departments = school.departments.all()  # type: ignore[attr-defined]
        self.assertIn(department, departments)

        # Test forward relationship
        self.assertEqual(department.school, school)

    def test_subject_properties(self):
        """Test Subject model properties"""
        school = School.objects.create(name="테스트대학교")
        department = Department.objects.create(name="테스트학과", school=school)

        subject = Subject.objects.create(
            title="프로퍼티 테스트",
            context="문제 배경입니다",
            problems=[
                {
                    "number": "1",
                    "type": "기초소묘",
                    "content": "정물을 소묘하시오",
                    "conditions": ["4B 연필 사용", "시간 3시간"],
                },
                {
                    "number": "2",
                    "type": "기초디자인",
                    "content": "주어진 조건으로 디자인하시오",
                    "conditions": ["A3 용지 사용"],
                },
            ],
            general_info={"notes": ["총 시험시간 5시간", "휴식시간 10분"]},
            keywords=["소묘", "디자인"],
            year=2024,
            exam_period="정시",
            school=school,
            department=department,
        )

        # Test content property
        content = subject.content
        self.assertIn("문제 배경입니다", content)
        self.assertIn("정물을 소묘하시오", content)
        self.assertIn("주어진 조건으로 디자인하시오", content)

        # Test conditions property
        conditions = subject.conditions
        self.assertIn("4B 연필 사용", conditions)
        self.assertIn("A3 용지 사용", conditions)
        self.assertIn("총 시험시간 5시간", conditions)
