"""CSV repository for reading and writing ticket data."""

from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from src.domain.evaluation import EvaluationResult
from src.domain.ticket import Reply, Ticket, TicketReplyPair

logger = structlog.get_logger()


class CSVRepository:
    """Repository for CSV file operations.

    Handles reading input tickets and writing evaluated results to CSV files.
    """

    def read_tickets(self, file_path: str) -> list[TicketReplyPair]:
        """Read tickets and replies from CSV file.

        Args:
            file_path: Path to the input CSV file.

        Returns:
            List of TicketReplyPair objects.

        Raises:
            FileNotFoundError: If the file doesn't exist.
            ValueError: If required columns are missing.
            pd.errors.EmptyDataError: If the file is empty.
        """
        path = Path(file_path)

        if not path.exists():
            logger.error("csv_file_not_found", file_path=file_path)
            raise FileNotFoundError(f"CSV file not found: {file_path}")

        logger.info("reading_csv", file_path=file_path)

        try:
            df = pd.read_csv(path)

            # Validate required columns
            required_columns = {"ticket", "reply"}
            if not required_columns.issubset(df.columns):
                missing = required_columns - set(df.columns)
                raise ValueError(
                    f"CSV must contain 'ticket' and 'reply' columns. Missing: {missing}"
                )

            # Convert to domain objects
            pairs = []
            for idx, row in df.iterrows():
                try:
                    pair = TicketReplyPair(
                        ticket=Ticket(content=str(row["ticket"])),
                        reply=Reply(content=str(row["reply"])),
                    )
                    pairs.append(pair)
                except ValueError as e:
                    logger.warning(
                        "invalid_row_skipped",
                        row_index=idx,
                        error=str(e),
                    )
                    continue

            logger.info("csv_read_success", total_pairs=len(pairs))
            return pairs

        except pd.errors.EmptyDataError as e:
            logger.error("empty_csv_file", file_path=file_path)
            raise ValueError(f"CSV file is empty: {file_path}") from e

    def write_evaluations(
        self,
        file_path: str,
        pairs: list[TicketReplyPair],
        evaluations: list[EvaluationResult],
    ) -> None:
        """Write evaluation results to CSV file.

        Args:
            file_path: Path to the output CSV file.
            pairs: List of original ticket-reply pairs.
            evaluations: List of evaluation results.

        Raises:
            ValueError: If pairs and evaluations have different lengths.
        """
        if len(pairs) != len(evaluations):
            raise ValueError(f"Mismatch: {len(pairs)} pairs but {len(evaluations)} evaluations")

        logger.info("writing_csv", file_path=file_path, count=len(evaluations))

        # Prepare data for DataFrame
        data: dict[str, list[Any]] = {
            "ticket": [pair.ticket.content for pair in pairs],
            "reply": [pair.reply.content for pair in pairs],
            "content_score": [eval.content_score for eval in evaluations],
            "content_explanation": [eval.content_explanation for eval in evaluations],
            "format_score": [eval.format_score for eval in evaluations],
            "format_explanation": [eval.format_explanation for eval in evaluations],
        }

        # Create DataFrame and write to CSV
        df = pd.DataFrame(data)
        output_path = Path(file_path)

        # Create parent directory if it doesn't exist
        output_path.parent.mkdir(parents=True, exist_ok=True)

        df.to_csv(output_path, index=False)

        logger.info("csv_write_success", file_path=file_path, rows=len(df))
