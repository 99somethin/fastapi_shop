from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, ForeignKey, DateTime, CheckConstraint, Boolean

from datetime import datetime

from app.database import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.users import User
    from app.models.products import Products


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    comment_date: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now
    )
    grade: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    user: Mapped["User"] = relationship("User", back_populates="reviews")

    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id"), nullable=False
    )
    product: Mapped["Products"] = relationship("Products", back_populates="reviews")

    __table_args__ = (
        CheckConstraint("grade >= 1 AND grade <= 5", name="rating_range"),
    )
