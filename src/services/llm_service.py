"""LLM evaluation service."""

import asyncio

import structlog
from tqdm.asyncio import tqdm

from src.domain.evaluation import EvaluationResult
from src.domain.ticket import TicketReplyPair
from src.infrastructure.openai_client import OpenAIClient

logger = structlog.get_logger()


class LLMService:
    """Service for evaluating ticket replies using LLM.

    This service orchestrates the evaluation of ticket-reply pairs
    using the OpenAI client with concurrent processing and rate limiting.

    Attributes:
        client: OpenAI client for API calls.
        max_concurrent: Maximum number of concurrent evaluations.
    """

    def __init__(self, client: OpenAIClient, max_concurrent: int = 5) -> None:
        """Initialize LLM service.

        Args:
            client: OpenAI client instance.
            max_concurrent: Maximum concurrent API requests.
        """
        self.client = client
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)
        logger.info("llm_service_initialized", max_concurrent=max_concurrent)

    async def evaluate_single(self, pair: TicketReplyPair) -> EvaluationResult:
        """Evaluate a single ticket-reply pair.

        Args:
            pair: TicketReplyPair to evaluate.

        Returns:
            EvaluationResult with scores and explanations.

        Raises:
            Exception: If evaluation fails after retries.
        """
        async with self.semaphore:
            return await self.client.evaluate_ticket_reply(
                ticket=pair.ticket.content,
                reply=pair.reply.content,
            )

    async def evaluate_batch(
        self, pairs: list[TicketReplyPair], show_progress: bool = True
    ) -> list[EvaluationResult]:
        """Evaluate multiple ticket-reply pairs concurrently.

        Args:
            pairs: List of TicketReplyPair to evaluate.
            show_progress: Whether to show progress bar.

        Returns:
            List of EvaluationResult in the same order as input.

        Raises:
            Exception: If any evaluation fails after retries.
        """
        logger.info("batch_evaluation_started", total_pairs=len(pairs))

        # Create tasks for all evaluations
        tasks = [self.evaluate_single(pair) for pair in pairs]

        # Execute with progress bar if requested
        if show_progress:
            results = []
            for coro in tqdm.as_completed(
                tasks,
                total=len(tasks),
                desc="Evaluating tickets",
                unit="ticket",
            ):
                result = await coro
                results.append(result)
            # Note: tqdm.as_completed returns results in completion order
            # We need to maintain original order, so let's use gather instead
            results = await asyncio.gather(*tasks)
        else:
            results = await asyncio.gather(*tasks)

        logger.info("batch_evaluation_completed", total_results=len(results))
        return results
