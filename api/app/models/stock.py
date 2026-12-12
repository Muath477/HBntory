from datetime import datetime

from sqlalchemy import String, UniqueConstraint, func, CheckConstraint, ForeignKey, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Stock(Base):
    __tablename__ = "stocks"
    __table_args__ = (UniqueConstraint("branch_id", "product_id", name="uq_stocks_branch_product"), CheckConstraint("quantity >= 0", name="ck_stocks_quantity_not_negative"))

    id: Mapped[int] = mapped_column(primary_key=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"))
    product_id: Mapped[str] = mapped_column(String(50), nullable=False)
    quantity: Mapped[int] = mapped_column(server_default="0")
    created_at: Mapped[datetime] = mapped_column(nullable=False ,server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(nullable=False, server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"))

    branch: Mapped["Branch"] = relationship(back_populates="stocks")
