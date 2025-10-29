"""Ticket and reply domain models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Ticket:
    """Customer support ticket.

    Attributes:
        content: The ticket message from the customer.
    """

    content: str

    def __post_init__(self) -> None:
        """Validate ticket content."""
        if not self.content or not self.content.strip():
            raise ValueError("Ticket content cannot be empty")


@dataclass(frozen=True)
class Reply:
    """AI-generated reply to a customer support ticket.

    Attributes:
        content: The AI-generated response message.
    """

    content: str

    def __post_init__(self) -> None:
        """Validate reply content."""
        if not self.content or not self.content.strip():
            raise ValueError("Reply content cannot be empty")


@dataclass(frozen=True)
class TicketReplyPair:
    """A pair of ticket and its reply for evaluation.

    Attributes:
        ticket: The customer support ticket.
        reply: The AI-generated reply.
    """

    ticket: Ticket
    reply: Reply
