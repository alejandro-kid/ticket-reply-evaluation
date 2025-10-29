"""Mock responses for testing."""

from src.domain.evaluation import EvaluationResult

# Sample evaluation results for testing
SAMPLE_EVALUATION_GOOD = EvaluationResult(
    content_score=4,
    content_explanation="Reply addresses the main issue but could provide more specific details about next steps.",
    format_score=5,
    format_explanation="Excellent structure with professional tone and no grammatical errors.",
)

SAMPLE_EVALUATION_POOR = EvaluationResult(
    content_score=2,
    content_explanation="Reply is too generic and doesn't address the specific customer concern.",
    format_score=3,
    format_explanation="Acceptable format but lacks proper structure and contains minor grammatical issues.",
)

SAMPLE_EVALUATION_EXCELLENT = EvaluationResult(
    content_score=5,
    content_explanation="Perfect response that fully addresses all customer concerns with actionable solutions.",
    format_score=5,
    format_explanation="Impeccable formatting with clear structure, professional tone, and perfect grammar.",
)


def get_mock_llm_response(content_score: int = 4, format_score: int = 5) -> dict:
    """Generate a mock LLM response in the expected JSON format.

    Args:
        content_score: Score for content quality (1-5).
        format_score: Score for format quality (1-5).

    Returns:
        Dictionary matching the expected LLM response structure.
    """
    return {
        "content_score": content_score,
        "content_explanation": f"Mock explanation for content score {content_score}.",
        "format_score": format_score,
        "format_explanation": f"Mock explanation for format score {format_score}.",
    }
