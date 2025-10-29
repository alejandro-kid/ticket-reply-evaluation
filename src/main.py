"""Main entry point for the ticket evaluation system."""

import argparse
import asyncio
import sys
from pathlib import Path

import structlog

from src.config.settings import Settings
from src.infrastructure.csv_repository import CSVRepository
from src.infrastructure.openai_client import OpenAIClient
from src.services.csv_service import CSVService
from src.services.llm_service import LLMService

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging_level=20),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


async def process_tickets(
    input_path: str,
    output_path: str,
    max_concurrent: int = 5,
    show_progress: bool = True,
) -> tuple[int, int]:
    """Process tickets from CSV file and write evaluated results.

    Args:
        input_path: Path to input CSV file with tickets and replies.
        output_path: Path to output CSV file for evaluation results.
        max_concurrent: Maximum number of concurrent API requests.
        show_progress: Whether to show progress bar.

    Returns:
        Tuple of (total_processed, total_failed).

    Raises:
        FileNotFoundError: If input file doesn't exist.
        ValueError: If settings or CSV format is invalid.
    """
    # Load settings from environment
    try:
        settings = Settings()
    except Exception as e:
        logger.error("settings_load_failed", error=str(e))
        raise ValueError(f"Failed to load settings: {e}") from e

    # Initialize components
    openai_client = OpenAIClient(settings)
    repository = CSVRepository()
    llm_service = LLMService(openai_client, max_concurrent=max_concurrent)
    csv_service = CSVService(repository, llm_service)

    try:
        # Process the CSV file
        processed, failed = await csv_service.process_file(
            input_path=input_path,
            output_path=output_path,
            show_progress=show_progress,
        )

        logger.info(
            "processing_complete",
            processed=processed,
            failed=failed,
            output_file=output_path,
        )

        return processed, failed

    finally:
        # Clean up resources
        await openai_client.close()


def parse_args() -> argparse.Namespace:
    """Parse command line arguments.

    Returns:
        Parsed command line arguments.
    """
    parser = argparse.ArgumentParser(
        description="Evaluate AI-generated ticket replies using LLM",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.main tickets.csv tickets_evaluated.csv
  python -m src.main input.csv output.csv --max-concurrent 10
        """,
    )

    parser.add_argument(
        "input",
        type=str,
        help="Path to input CSV file (must contain 'ticket' and 'reply' columns)",
    )

    parser.add_argument(
        "output",
        type=str,
        help="Path to output CSV file for evaluation results",
    )

    parser.add_argument(
        "--max-concurrent",
        type=int,
        default=5,
        help="Maximum number of concurrent API requests (default: 5)",
    )

    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Disable progress bar",
    )

    return parser.parse_args()


def main() -> int:
    """Main entry point.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    args = parse_args()

    # Validate input file exists
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        return 1

    # Validate max_concurrent
    if args.max_concurrent < 1 or args.max_concurrent > 20:
        print(
            f"Error: max-concurrent must be between 1 and 20, got {args.max_concurrent}",
            file=sys.stderr,
        )
        return 1

    try:
        # Run async processing
        processed, failed = asyncio.run(
            process_tickets(
                input_path=args.input,
                output_path=args.output,
                max_concurrent=args.max_concurrent,
                show_progress=not args.no_progress,
            )
        )

        print("\n✓ Processing complete!")
        print(f"  Processed: {processed} tickets")
        if failed > 0:
            print(f"  Failed: {failed} tickets")
        print(f"  Output: {args.output}")

        return 0

    except KeyboardInterrupt:
        print("\n\nInterrupted by user", file=sys.stderr)
        return 130

    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        logger.exception("unexpected_error")
        return 1


if __name__ == "__main__":
    sys.exit(main())
