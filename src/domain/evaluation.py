"""Evaluation result domain model."""

from pydantic import BaseModel, Field, field_validator


class EvaluationResult(BaseModel):
    """Result of evaluating a ticket reply.

    This model uses Pydantic for validation to ensure LLM responses
    match the expected format and constraints.

    Attributes:
        content_score: Score for content quality (1-5).
        content_explanation: Brief explanation of content score.
        format_score: Score for format quality (1-5).
        format_explanation: Brief explanation of format score.
    """

    content_score: int = Field(..., ge=1, le=5, description="Content quality score (1-5)")
    content_explanation: str = Field(
        ..., min_length=10, max_length=500, description="Content score explanation"
    )
    format_score: int = Field(..., ge=1, le=5, description="Format quality score (1-5)")
    format_explanation: str = Field(
        ..., min_length=10, max_length=500, description="Format score explanation"
    )

    @field_validator("content_explanation", "format_explanation")
    @classmethod
    def explanation_not_empty(cls, v: str) -> str:
        """Ensure explanations are not just whitespace.

        Args:
            v: The explanation string to validate.

        Returns:
            The validated explanation string.

        Raises:
            ValueError: If explanation is empty or only whitespace.
        """
        if not v.strip():
            raise ValueError("Explanation cannot be empty or only whitespace")
        return v.strip()

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "content_score": 4,
                    "content_explanation": "The reply addresses the main issue but lacks specific action steps.",
                    "format_score": 5,
                    "format_explanation": "Excellent structure with clear paragraphs and professional tone.",
                }
            ]
        }
    }
