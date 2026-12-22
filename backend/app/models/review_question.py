import uuid
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import UTCDateTime
from app.core.review_questions import describe_question
from app.database import Base


class ReviewQuestion(Base):
    __tablename__ = "review_questions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    document_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    field_affected: Mapped[str | None] = mapped_column(String(100), nullable=True)
    suggested_answers: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_answered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), nullable=False
    )
    answered_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    document: Mapped["Document"] = relationship(back_populates="review_questions")

    @property
    def answer_mode(self) -> str:
        return describe_question(self.question, self.field_affected, self.suggested_answers).answer_mode

    @property
    def target_field(self) -> str | None:
        """Feld, auf das die Antwort wirkt (gespeichert oder aus dem Fragetext abgeleitet)."""
        return describe_question(self.question, self.field_affected, self.suggested_answers).field


from app.models.document import Document  # noqa: E402
