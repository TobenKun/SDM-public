"""
Mixins for Django views to reduce code duplication
"""

from typing import Any, Dict

from django.db.models import QuerySet


class QuerySetFilterMixin:
    """Mixin to handle common filtering operations for Subject model"""

    def apply_filters(self, queryset: QuerySet, filters: Dict[str, Any]) -> QuerySet:
        """
        Apply multiple filters to queryset based on provided filter dictionary

        Args:
            queryset: Base queryset to filter
            filters: Dictionary of filter parameters

        Returns:
            Filtered queryset
        """
        # Filter by school
        if filters.get("school_id"):
            queryset = queryset.filter(school_id=filters["school_id"])

        # Filter by department
        if filters.get("department_id"):
            queryset = queryset.filter(department_id=filters["department_id"])

        # Filter by year
        if filters.get("year"):
            queryset = queryset.filter(year=filters["year"])

        # Filter by exam period
        if filters.get("exam_period"):
            queryset = queryset.filter(exam_period=filters["exam_period"])

        # Filter by AI generated status
        if filters.get("is_ai_generated") is not None:
            is_ai_generated = filters["is_ai_generated"]
            if isinstance(is_ai_generated, str):
                if is_ai_generated.lower() in ["true", "1"]:
                    queryset = queryset.filter(is_ai_generated=True)
                elif is_ai_generated.lower() in ["false", "0"]:
                    queryset = queryset.filter(is_ai_generated=False)
            elif isinstance(is_ai_generated, bool):
                queryset = queryset.filter(is_ai_generated=is_ai_generated)

        return queryset

    def get_filter_params(self, request) -> Dict[str, Any]:
        """
        Extract filter parameters from request query params

        Args:
            request: Django request object

        Returns:
            Dictionary of filter parameters
        """
        return {
            "school_id": request.query_params.get("school_id"),
            "department_id": request.query_params.get("department_id"),
            "year": request.query_params.get("year"),
            "exam_period": request.query_params.get("exam_period"),
            "is_ai_generated": request.query_params.get("is_ai_generated"),
        }
