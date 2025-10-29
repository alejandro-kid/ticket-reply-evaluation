"""OpenAI API client with retry logic."""

import json

import structlog
from openai import AsyncOpenAI
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.config.settings import Settings
from src.domain.evaluation import EvaluationResult

logger = structlog.get_logger()


# JSON Schema for structured output
EVALUATION_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "ticket_evaluation",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "content_score": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 5,
                    "description": "Score for content quality (1-5)",
                },
                "content_explanation": {
                    "type": "string",
                    "description": "Brief explanation of content score (1-2 sentences)",
                },
                "format_score": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 5,
                    "description": "Score for format quality (1-5)",
                },
                "format_explanation": {
                    "type": "string",
                    "description": "Brief explanation of format score (1-2 sentences)",
                },
            },
            "required": [
                "content_score",
                "content_explanation",
                "format_score",
                "format_explanation",
            ],
            "additionalProperties": False,
        },
    },
}


class OpenAIClient:
    """OpenAI API client with automatic retry logic.

    This client wraps the OpenAI API and provides automatic retry
    with exponential backoff for failed requests.

    Attributes:
        settings: Application settings.
        client: Async OpenAI client instance.
    """

    def __init__(self, settings: Settings) -> None:
        """Initialize OpenAI client.

        Args:
            settings: Application settings with API key and model config.
        """
        self.settings = settings
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            timeout=float(settings.request_timeout),
        )
        logger.info(
            "openai_client_initialized",
            model=settings.openai_model,
            timeout=settings.request_timeout,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((Exception,)),
        reraise=True,
    )
    async def evaluate_ticket_reply(self, ticket: str, reply: str) -> EvaluationResult:
        """Evaluate a ticket reply using LLM.

        This method automatically retries on failure with exponential backoff.

        Args:
            ticket: The customer support ticket message.
            reply: The AI-generated reply to evaluate.

        Returns:
            EvaluationResult containing scores and explanations.

        Raises:
            openai.RateLimitError: If rate limit is exceeded after retries.
            openai.APIError: If API returns an error after retries.
            ValidationError: If response format is invalid.
        """
        logger.info(
            "evaluate_ticket_request",
            ticket_length=len(ticket),
            reply_length=len(reply),
        )

        try:
            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {
                        "role": "user",
                        "content": self._get_user_prompt(ticket, reply),
                    },
                ],
                response_format=EVALUATION_SCHEMA,
                temperature=0.3,
            )

            # Parse response content
            content = response.choices[0].message.content
            if content is None:
                raise ValueError("Empty response from LLM")

            evaluation_data = json.loads(content)

            # Validate with Pydantic
            result = EvaluationResult(**evaluation_data)

            logger.info(
                "evaluate_ticket_success",
                content_score=result.content_score,
                format_score=result.format_score,
            )

            return result

        except Exception as e:
            logger.error(
                "evaluate_ticket_error",
                error=str(e),
                error_type=type(e).__name__,
            )
            raise

    def _get_system_prompt(self) -> str:
        """Get the system prompt for evaluation.

        Returns:
            System prompt string with evaluation instructions.
        """
        return """You are an expert evaluator of customer support responses.

Your task is to evaluate AI-generated replies to customer support tickets along two dimensions:

1. CONTENT (relevance, correctness, completeness):
   - Does the reply address the customer's question/issue?
   - Is the information accurate and helpful?
   - Are all aspects of the ticket covered?

2. FORMAT (clarity, structure, grammar/spelling):
   - Is the reply well-structured and easy to understand?
   - Is the grammar and spelling correct?
   - Is the tone professional and appropriate?

Scoring scale (1-5):
- 5: Excellent - No issues, exemplary quality
- 4: Good - Minor issues, overall high quality
- 3: Adequate - Some issues, acceptable quality
- 2: Poor - Significant issues, needs improvement
- 1: Unacceptable - Major issues, completely inadequate

Provide brief explanations (1-2 sentences) justifying each score."""

    def _get_user_prompt(self, ticket: str, reply: str) -> str:
        """Get the user prompt with ticket and reply.

        Args:
            ticket: Customer support ticket.
            reply: AI-generated reply.

        Returns:
            Formatted user prompt string.
        """
        return f"""Evaluate this customer support interaction:

CUSTOMER TICKET:
{ticket}

AI-GENERATED REPLY:
{reply}

Provide your evaluation following the JSON schema."""

    async def close(self) -> None:
        """Close the OpenAI client connection."""
        await self.client.close()
        logger.info("openai_client_closed")
