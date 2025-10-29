"""CSV processing service."""

import structlog

from src.infrastructure.csv_repository import CSVRepository
from src.services.llm_service import LLMService

logger = structlog.get_logger()


class CSVService:
    """Service for processing CSV files with ticket evaluations.

    This service coordinates reading tickets from CSV, evaluating them
    using LLM, and writing results back to CSV.

    Attributes:
        repository: CSV repository for file operations.
        llm_service: LLM service for evaluations.
    """

    def __init__(self, repository: CSVRepository, llm_service: LLMService) -> None:
        """Initialize CSV service.

        Args:
            repository: CSV repository instance.
            llm_service: LLM service instance.
        """
        self.repository = repository
        self.llm_service = llm_service
        logger.info("csv_service_initialized")

    async def process_file(
        self,
        input_path: str,
        output_path: str,
        show_progress: bool = True,
    ) -> tuple[int, int]:
        """Process a CSV file: read, evaluate, and write results.

        Args:
            input_path: Path to input CSV file.
            output_path: Path to output CSV file.
            show_progress: Whether to show progress bar.

        Returns:
            Tuple of (total_processed, total_failed).

        Raises:
            FileNotFoundError: If input file doesn't exist.
            ValueError: If CSV format is invalid.
        """
        logger.info(
            "csv_processing_started",
            input_path=input_path,
            output_path=output_path,
        )

        # Read tickets from CSV
        pairs = self.repository.read_tickets(input_path)

        if not pairs:
            logger.warning("no_valid_tickets_found")
            return (0, 0)

        # Evaluate all pairs
        try:
            evaluations = await self.llm_service.evaluate_batch(pairs, show_progress=show_progress)

            # Write results to CSV
            self.repository.write_evaluations(output_path, pairs, evaluations)

            logger.info(
                "csv_processing_completed",
                total_processed=len(evaluations),
                output_path=output_path,
            )

            return (len(evaluations), 0)

        except Exception as e:
            logger.error(
                "csv_processing_failed",
                error=str(e),
                error_type=type(e).__name__,
            )
            raise
