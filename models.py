from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.db import Base


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    monthly_limit: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    categories: Mapped[list['Category']] = relationship(
        back_populates='user',
        cascade='all, delete-orphan',
    )
    transactions: Mapped[list['Transaction']] = relationship(
        back_populates='user',
        cascade='all, delete-orphan',
    )


class Category(Base):
    __tablename__ = 'categories'
    __table_args__ = (
        UniqueConstraint(
            'user_id',
            'transaction_type',
            'name',
            name='uq_user_category_type_name',
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey('users.id', ondelete='CASCADE'),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(64))
    transaction_type: Mapped[str] = mapped_column(String(16))
    limit_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    user: Mapped['User'] = relationship(back_populates='categories')
    transactions: Mapped[list['Transaction']] = relationship(
        back_populates='category',
    )


class Transaction(Base):
    __tablename__ = 'transactions'

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey('users.id', ondelete='CASCADE'),
        index=True,
    )
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey('categories.id', ondelete='SET NULL'),
        nullable=True,
    )
    transaction_type: Mapped[str] = mapped_column(String(16), index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    user: Mapped['User'] = relationship(back_populates='transactions')
    category: Mapped['Category | None'] = relationship(back_populates='transactions')
