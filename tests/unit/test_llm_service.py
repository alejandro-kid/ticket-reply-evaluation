"""Unit tests for LLM service."""

import pytest
from pytest_mock import MockerFixture

from src.domain.evaluation import EvaluationResult
from src.domain.ticket import Reply, Ticket, TicketReplyPair
from src.infrastructure.openai_client import OpenAIClient
from src.services.llm_service import LLMService
from tests.fixtures.mock_responses import SAMPLE_EVALUATION_GOOD


class TestLLMService:
    """Tests for LLMService."""

    @pytest.fixture
    def mock_client(self, mocker: MockerFixture) -> OpenAIClient:
        """Create a mock OpenAI client."""
        client = mocker.Mock(spec=OpenAIClient)
        client.evaluate_ticket_reply = mocker.AsyncMock(return_value=SAMPLE_EVALUATION_GOOD)
        return client

    @pytest.fixture
    def service(self, mock_client: OpenAIClient) -> LLMService:
        """Create LLM service with mocked client."""
        return LLMService(client=mock_client, max_concurrent=3)

    @pytest.mark.asyncio
    async def test_evaluate_single_success(
        self, service: LLMService, mock_client: OpenAIClient
    ) -> None:
        """Test evaluating a single ticket-reply pair."""
        pair = TicketReplyPair(
            ticket=Ticket(content="Help me"),
            reply=Reply(content="I'll help"),
        )

        result = await service.evaluate_single(pair)

        assert isinstance(result, EvaluationResult)
        assert result.content_score == 4
        assert result.format_score == 5

        # Verify client was called correctly
        mock_client.evaluate_ticket_reply.assert_called_once_with(
            ticket="Help me", reply="I'll help"
        )

    @pytest.mark.asyncio
    async def test_evaluate_batch_success(
        self, service: LLMService, mock_client: OpenAIClient
    ) -> None:
        """Test evaluating multiple pairs concurrently."""
        pairs = [
            TicketReplyPair(
                ticket=Ticket(content=f"Ticket {i}"),
                reply=Reply(content=f"Reply {i}"),
            )
            for i in range(3)
        ]

        results = await service.evaluate_batch(pairs, show_progress=False)

        assert len(results) == 3
        assert all(isinstance(r, EvaluationResult) for r in results)

        # Verify client was called for each pair
        assert mock_client.evaluate_ticket_reply.call_count == 3

    @pytest.mark.asyncio
    async def test_evaluate_batch_empty_list(
        self, service: LLMService, mock_client: OpenAIClient
    ) -> None:
        """Test evaluating an empty list of pairs."""
        results = await service.evaluate_batch([], show_progress=False)

        assert len(results) == 0
        mock_client.evaluate_ticket_reply.assert_not_called()

    @pytest.mark.asyncio
    async def test_evaluate_single_client_error_propagates(self, mocker: MockerFixture) -> None:
        """Test that client errors propagate correctly."""
        mock_client = mocker.Mock(spec=OpenAIClient)
        mock_client.evaluate_ticket_reply = mocker.AsyncMock(side_effect=Exception("API Error"))

        service = LLMService(client=mock_client, max_concurrent=3)
        pair = TicketReplyPair(
            ticket=Ticket(content="Test"),
            reply=Reply(content="Test"),
        )

        with pytest.raises(Exception, match="API Error"):
            await service.evaluate_single(pair)

    @pytest.mark.asyncio
    async def test_concurrent_limit_respected(
        self, service: LLMService, mock_client: OpenAIClient, mocker: MockerFixture
    ) -> None:
        """Test that concurrency limit is respected."""
        # Track concurrent executions
        concurrent_count = 0
        max_concurrent_seen = 0

        async def mock_evaluate(*args, **kwargs):
            nonlocal concurrent_count, max_concurrent_seen
            concurrent_count += 1
            max_concurrent_seen = max(max_concurrent_seen, concurrent_count)

            # Simulate some async work
            import asyncio

            await asyncio.sleep(0.01)

            concurrent_count -= 1
            return SAMPLE_EVALUATION_GOOD

        mock_client.evaluate_ticket_reply = mock_evaluate

        pairs = [
            TicketReplyPair(
                ticket=Ticket(content=f"Ticket {i}"),
                reply=Reply(content=f"Reply {i}"),
            )
            for i in range(10)
        ]

        await service.evaluate_batch(pairs, show_progress=False)

        # Verify max concurrent was respected (service initialized with 3)
        assert max_concurrent_seen <= 3
