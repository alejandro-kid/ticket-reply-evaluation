"""Integration tests for full evaluation flow."""

import pandas as pd
import pytest
from pytest_mock import MockerFixture

from src.config.settings import Settings
from src.infrastructure.csv_repository import CSVRepository
from src.infrastructure.openai_client import OpenAIClient
from src.services.csv_service import CSVService
from src.services.llm_service import LLMService
from tests.fixtures.mock_responses import SAMPLE_EVALUATION_GOOD


@pytest.fixture
def mock_settings(mocker: MockerFixture) -> Settings:
    """Create mock settings for testing."""
    return Settings(
        openai_api_key="sk-test-key-1234567890abcdef",  # Valid format
        openai_model="gpt-4o",
        max_retries=3,
        request_timeout=30,
        max_concurrent_requests=5,
    )


@pytest.fixture
def sample_input_csv(tmp_path):
    """Create a sample input CSV file."""
    csv_path = tmp_path / "input_tickets.csv"
    df = pd.DataFrame(
        {
            "ticket": [
                "My order hasn't arrived",
                "Can't reset password",
                "Product is damaged",
            ],
            "reply": [
                "I'll check your order status",
                "Let me help you with that",
                "We'll send a replacement",
            ],
        }
    )
    df.to_csv(csv_path, index=False)
    return str(csv_path)


@pytest.mark.asyncio
async def test_full_csv_processing_flow(
    sample_input_csv: str,
    tmp_path,
    mocker: MockerFixture,
    mock_settings: Settings,
) -> None:
    """Test complete flow: read CSV -> evaluate -> write results."""
    output_path = tmp_path / "output_evaluated.csv"

    # Mock the OpenAI client to avoid real API calls
    mock_client = mocker.Mock(spec=OpenAIClient)
    mock_client.evaluate_ticket_reply = mocker.AsyncMock(return_value=SAMPLE_EVALUATION_GOOD)

    # Initialize components
    repository = CSVRepository()
    llm_service = LLMService(client=mock_client, max_concurrent=3)
    csv_service = CSVService(repository=repository, llm_service=llm_service)

    # Process the file
    processed, failed = await csv_service.process_file(
        input_path=sample_input_csv,
        output_path=str(output_path),
        show_progress=False,
    )

    # Verify processing stats
    assert processed == 3
    assert failed == 0

    # Verify output file exists
    assert output_path.exists()

    # Verify output content
    result_df = pd.read_csv(output_path)
    assert len(result_df) == 3

    # Verify all required columns exist
    expected_columns = [
        "ticket",
        "reply",
        "content_score",
        "content_explanation",
        "format_score",
        "format_explanation",
    ]
    assert list(result_df.columns) == expected_columns

    # Verify data types and values
    assert result_df["content_score"].dtype == "int64"
    assert result_df["format_score"].dtype == "int64"
    assert all(result_df["content_score"] == 4)
    assert all(result_df["format_score"] == 5)

    # Verify original data preserved
    assert result_df.iloc[0]["ticket"] == "My order hasn't arrived"
    assert result_df.iloc[0]["reply"] == "I'll check your order status"


@pytest.mark.asyncio
async def test_integration_with_invalid_csv(
    tmp_path,
    mocker: MockerFixture,
    mock_settings: Settings,
) -> None:
    """Test error handling with invalid CSV file."""
    # Create CSV with wrong columns
    invalid_csv = tmp_path / "invalid.csv"
    df = pd.DataFrame({"wrong_column": ["data"]})
    df.to_csv(invalid_csv, index=False)

    output_path = tmp_path / "output.csv"

    # Mock client
    mock_client = mocker.Mock(spec=OpenAIClient)

    # Initialize components
    repository = CSVRepository()
    llm_service = LLMService(client=mock_client, max_concurrent=3)
    csv_service = CSVService(repository=repository, llm_service=llm_service)

    # Expect ValueError for missing columns
    with pytest.raises(ValueError, match="must contain 'ticket' and 'reply'"):
        await csv_service.process_file(
            input_path=str(invalid_csv),
            output_path=str(output_path),
            show_progress=False,
        )


@pytest.mark.asyncio
async def test_integration_with_empty_csv(
    tmp_path,
    mocker: MockerFixture,
    mock_settings: Settings,
) -> None:
    """Test handling of CSV with no valid rows."""
    # Create CSV with headers but no data
    empty_csv = tmp_path / "empty.csv"
    df = pd.DataFrame({"ticket": [], "reply": []})
    df.to_csv(empty_csv, index=False)

    output_path = tmp_path / "output.csv"

    # Mock client
    mock_client = mocker.Mock(spec=OpenAIClient)

    # Initialize components
    repository = CSVRepository()
    llm_service = LLMService(client=mock_client, max_concurrent=3)
    csv_service = CSVService(repository=repository, llm_service=llm_service)

    # Process should complete but with 0 processed
    processed, failed = await csv_service.process_file(
        input_path=str(empty_csv),
        output_path=str(output_path),
        show_progress=False,
    )

    assert processed == 0
    assert failed == 0
