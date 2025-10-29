"""Unit tests for domain models."""

import pytest
from pydantic import ValidationError

from src.domain.evaluation import EvaluationResult
from src.domain.ticket import Reply, Ticket, TicketReplyPair


class TestTicket:
    """Tests for Ticket model."""

    def test_create_valid_ticket(self) -> None:
        """Test creating a valid ticket."""
        ticket = Ticket(content="Help me with my order")
        assert ticket.content == "Help me with my order"

    def test_ticket_empty_content_raises_error(self) -> None:
        """Test that empty content raises ValueError."""
        with pytest.raises(ValueError, match="Ticket content cannot be empty"):
            Ticket(content="")

    def test_ticket_whitespace_only_raises_error(self) -> None:
        """Test that whitespace-only content raises ValueError."""
        with pytest.raises(ValueError, match="Ticket content cannot be empty"):
            Ticket(content="   ")

    def test_ticket_is_immutable(self) -> None:
        """Test that Ticket is immutable (frozen dataclass)."""
        ticket = Ticket(content="Test")
        with pytest.raises(AttributeError):
            ticket.content = "New value"  # type: ignore


class TestReply:
    """Tests for Reply model."""

    def test_create_valid_reply(self) -> None:
        """Test creating a valid reply."""
        reply = Reply(content="I can help you with that")
        assert reply.content == "I can help you with that"

    def test_reply_empty_content_raises_error(self) -> None:
        """Test that empty content raises ValueError."""
        with pytest.raises(ValueError, match="Reply content cannot be empty"):
            Reply(content="")

    def test_reply_is_immutable(self) -> None:
        """Test that Reply is immutable (frozen dataclass)."""
        reply = Reply(content="Test")
        with pytest.raises(AttributeError):
            reply.content = "New value"  # type: ignore


class TestTicketReplyPair:
    """Tests for TicketReplyPair model."""

    def test_create_valid_pair(self) -> None:
        """Test creating a valid ticket-reply pair."""
        ticket = Ticket(content="Need help")
        reply = Reply(content="I'll help you")
        pair = TicketReplyPair(ticket=ticket, reply=reply)

        assert pair.ticket == ticket
        assert pair.reply == reply


class TestEvaluationResult:
    """Tests for EvaluationResult model."""

    def test_create_valid_evaluation(self) -> None:
        """Test creating a valid evaluation result."""
        evaluation = EvaluationResult(
            content_score=4,
            content_explanation="Good content with minor issues.",
            format_score=5,
            format_explanation="Excellent formatting and structure.",
        )

        assert evaluation.content_score == 4
        assert evaluation.format_score == 5

    def test_score_out_of_range_raises_error(self) -> None:
        """Test that scores outside 1-5 range raise error."""
        with pytest.raises(ValidationError):
            EvaluationResult(
                content_score=0,  # Invalid: too low
                content_explanation="Test",
                format_score=5,
                format_explanation="Test",
            )

        with pytest.raises(ValidationError):
            EvaluationResult(
                content_score=4,
                content_explanation="Test",
                format_score=6,  # Invalid: too high
                format_explanation="Test",
            )

    def test_explanation_too_short_raises_error(self) -> None:
        """Test that explanations shorter than 10 chars raise error."""
        with pytest.raises(ValidationError):
            EvaluationResult(
                content_score=4,
                content_explanation="Short",  # Too short
                format_score=5,
                format_explanation="Valid explanation here",
            )

    def test_explanation_empty_raises_error(self) -> None:
        """Test that empty explanations raise error."""
        with pytest.raises(ValidationError):
            EvaluationResult(
                content_score=4,
                content_explanation="          ",  # Whitespace only
                format_score=5,
                format_explanation="Valid explanation here",
            )

    def test_explanation_trimmed(self) -> None:
        """Test that explanations are trimmed."""
        evaluation = EvaluationResult(
            content_score=4,
            content_explanation="  Good content  ",
            format_score=5,
            format_explanation="  Excellent format  ",
        )

        assert evaluation.content_explanation == "Good content"
        assert evaluation.format_explanation == "Excellent format"
