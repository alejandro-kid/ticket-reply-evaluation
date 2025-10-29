"""Unit tests for CSV repository."""

import pandas as pd
import pytest

from src.domain.evaluation import EvaluationResult
from src.domain.ticket import Reply, Ticket, TicketReplyPair
from src.infrastructure.csv_repository import CSVRepository


class TestCSVRepository:
    """Tests for CSVRepository."""

    @pytest.fixture
    def repository(self) -> CSVRepository:
        """Create CSV repository instance."""
        return CSVRepository()

    @pytest.fixture
    def sample_csv_path(self, tmp_path):
        """Create a sample CSV file for testing."""
        csv_path = tmp_path / "test_tickets.csv"
        df = pd.DataFrame(
            {
                "ticket": ["Help with order", "Password reset"],
                "reply": ["I'll help you", "Let me assist"],
            }
        )
        df.to_csv(csv_path, index=False)
        return str(csv_path)

    def test_read_tickets_success(self, repository: CSVRepository, sample_csv_path: str) -> None:
        """Test reading tickets from valid CSV."""
        pairs = repository.read_tickets(sample_csv_path)

        assert len(pairs) == 2
        assert isinstance(pairs[0], TicketReplyPair)
        assert pairs[0].ticket.content == "Help with order"
        assert pairs[0].reply.content == "I'll help you"

    def test_read_tickets_file_not_found(self, repository: CSVRepository) -> None:
        """Test error when CSV file doesn't exist."""
        with pytest.raises(FileNotFoundError, match="CSV file not found"):
            repository.read_tickets("nonexistent.csv")

    def test_read_tickets_missing_columns(self, repository: CSVRepository, tmp_path) -> None:
        """Test error when required columns are missing."""
        csv_path = tmp_path / "invalid.csv"
        df = pd.DataFrame({"wrong_column": ["data"]})
        df.to_csv(csv_path, index=False)

        with pytest.raises(ValueError, match="must contain 'ticket' and 'reply'"):
            repository.read_tickets(str(csv_path))

    def test_write_evaluations_success(self, repository: CSVRepository, tmp_path) -> None:
        """Test writing evaluations to CSV."""
        output_path = tmp_path / "output.csv"

        pairs = [
            TicketReplyPair(
                ticket=Ticket(content="Test ticket"),
                reply=Reply(content="Test reply"),
            )
        ]

        evaluations = [
            EvaluationResult(
                content_score=4,
                content_explanation="Good content with details.",
                format_score=5,
                format_explanation="Excellent formatting.",
            )
        ]

        repository.write_evaluations(str(output_path), pairs, evaluations)

        # Verify file was created
        assert output_path.exists()

        # Read and verify content
        df = pd.read_csv(output_path)
        assert len(df) == 1
        assert list(df.columns) == [
            "ticket",
            "reply",
            "content_score",
            "content_explanation",
            "format_score",
            "format_explanation",
        ]
        assert df.iloc[0]["content_score"] == 4
        assert df.iloc[0]["format_score"] == 5

    def test_write_evaluations_mismatch_length(self, repository: CSVRepository, tmp_path) -> None:
        """Test error when pairs and evaluations have different lengths."""
        output_path = tmp_path / "output.csv"

        pairs = [
            TicketReplyPair(
                ticket=Ticket(content="Test"),
                reply=Reply(content="Test"),
            )
        ]

        evaluations = []  # Mismatch: 1 pair but 0 evaluations

        with pytest.raises(ValueError, match="Mismatch"):
            repository.write_evaluations(str(output_path), pairs, evaluations)
