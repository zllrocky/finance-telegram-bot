from collections.abc import Sequence
from decimal import Decimal

from sqlalchemy import case, extract, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from constants import (
    choice_category_expenses,
    choice_category_income,
    choice_type,
)
from models import Category, Transaction, User


def format_response(tx: Transaction) -> str:
    type_title = choice_type.get(tx.transaction_type, tx.transaction_type)
    category_name = tx.category.name if tx.category else 'Без категории'
    created_str = tx.created_at.strftime('%d.%m.%Y %H:%M')
    return (
        f'Транзакция №{tx.id}\n'
        f'Сумма: {tx.amount}\n'
        f'Тип транзакции: {type_title}\n'
        f'Категория: {category_name}\n'
        f'Время транзакции: {created_str}'
    )


async def ensure_user_exists(session: AsyncSession, user_id: int) -> User:
    user = await session.get(User, user_id)
    if user is not None:
        return user

    user = User(id=user_id)
    session.add(user)

    for name in choice_category_expenses.values():
        session.add(
            Category(user_id=user_id, name=name, transaction_type='expenses')
        )
    for name in choice_category_income.values():
        session.add(
            Category(user_id=user_id, name=name, transaction_type='income')
        )

    await session.flush()
    return user


async def get_user_categories(
    session: AsyncSession,
    user_id: int,
    transaction_type: str | None = None,
) -> Sequence[Category]:
    stmt = select(Category).where(Category.user_id == user_id)
    if transaction_type is not None:
        stmt = stmt.where(Category.transaction_type == transaction_type)
    stmt = stmt.order_by(Category.id)
    result = await session.execute(stmt)
    return result.scalars().all()


async def create_category(
    session: AsyncSession,
    user_id: int,
    transaction_type: str,
    name: str,
) -> Category | None:
    category = Category(
        user_id=user_id,
        transaction_type=transaction_type,
        name=name,
    )
    try:
        async with session.begin_nested():
            session.add(category)
            await session.flush()
    except IntegrityError:
        return None
    return category


async def delete_category(
    session: AsyncSession,
    user_id: int,
    category_id: int,
) -> str | None:
    stmt = select(Category).where(
        Category.id == category_id,
        Category.user_id == user_id,
    )
    result = await session.execute(stmt)
    category = result.scalar_one_or_none()
    if category is None:
        return None

    deleted_name = category.name
    await session.delete(category)
    return deleted_name


async def update_category_name(
    session: AsyncSession,
    user_id: int,
    category_id: int,
    new_name: str,
) -> bool:
    stmt = select(Category).where(
        Category.id == category_id,
        Category.user_id == user_id,
    )
    result = await session.execute(stmt)
    category = result.scalar_one_or_none()
    if category is None:
        return False

    try:
        async with session.begin_nested():
            category.name = new_name
            await session.flush()
    except IntegrityError:
        return False
    return True


async def set_limit_month(
    session: AsyncSession,
    user_id: int,
    amount: Decimal,
) -> None:
    user = await ensure_user_exists(session, user_id)
    user.monthly_limit = amount


async def set_limit_category(
    session: AsyncSession,
    user_id: int,
    category_id: int,
    amount: Decimal,
) -> Category | None:
    stmt = select(Category).where(
        Category.id == category_id,
        Category.user_id == user_id,
    )
    result = await session.execute(stmt)
    category = result.scalar_one_or_none()
    if category is None:
        return None

    category.limit_amount = amount
    return category


async def get_limits_status(
    session: AsyncSession,
    user_id: int,
) -> tuple[Decimal | None, Decimal, Sequence[Category]]:
    user = await ensure_user_exists(session, user_id)
    month_expenses = await get_month_expenses(session, user_id)
    stmt = (
        select(Category)
        .where(
            Category.user_id == user_id,
            Category.limit_amount.is_not(None),
        )
        .order_by(Category.id)
    )
    result = await session.execute(stmt)
    limited_categories = result.scalars().all()
    return user.monthly_limit, month_expenses, limited_categories


async def add_transaction(
    session: AsyncSession,
    user_id: int,
    category_id: int,
    transaction_type: str,
    amount: Decimal,
) -> Transaction | None:
    stmt = select(Category).where(
        Category.id == category_id,
        Category.user_id == user_id,
    )
    result = await session.execute(stmt)
    category = result.scalar_one_or_none()
    if category is None:
        return None

    tx = Transaction(
        user_id=user_id,
        category_id=category.id,
        transaction_type=transaction_type,
        amount=amount,
    )
    session.add(tx)
    await session.flush()
    await session.refresh(tx, attribute_names=['category'])
    return tx


async def get_day_expenses(session: AsyncSession, user_id: int) -> Decimal:
    stmt = select(
        func.coalesce(func.sum(Transaction.amount), Decimal('0.00'))
    ).where(
        Transaction.user_id == user_id,
        Transaction.transaction_type == 'expenses',
        func.date(Transaction.created_at) == func.current_date(),
    )
    result = await session.execute(stmt)
    return result.scalar_one()


async def get_month_expenses(session: AsyncSession, user_id: int) -> Decimal:
    stmt = select(
        func.coalesce(func.sum(Transaction.amount), Decimal('0.00'))
    ).where(
        Transaction.user_id == user_id,
        Transaction.transaction_type == 'expenses',
        extract('year', Transaction.created_at) == extract('year', func.now()),
        extract('month', Transaction.created_at) == extract('month', func.now()),
    )
    result = await session.execute(stmt)
    return result.scalar_one()


async def get_category_month_expenses(
    session: AsyncSession,
    user_id: int,
    category_id: int,
) -> Decimal:
    stmt = select(
        func.coalesce(func.sum(Transaction.amount), Decimal('0.00'))
    ).where(
        Transaction.user_id == user_id,
        Transaction.category_id == category_id,
        Transaction.transaction_type == 'expenses',
        extract('year', Transaction.created_at) == extract('year', func.now()),
        extract('month', Transaction.created_at) == extract('month', func.now()),
    )
    result = await session.execute(stmt)
    return result.scalar_one()


async def get_balance(session: AsyncSession, user_id: int) -> Decimal:
    signed_amount = case(
        (Transaction.transaction_type == 'income', Transaction.amount),
        else_=-Transaction.amount,
    )
    stmt = select(
        func.coalesce(func.sum(signed_amount), Decimal('0.00'))
    ).where(Transaction.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one()


async def get_expenses_by_category(
    session: AsyncSession,
    user_id: int,
) -> list[tuple[str, Decimal]]:
    category_label = func.coalesce(Category.name, 'Удалённая категория')
    total_expr = func.sum(Transaction.amount)
    stmt = (
        select(category_label, total_expr)
        .outerjoin(Category, Transaction.category_id == Category.id)
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == 'expenses',
        )
        .group_by(Category.name)
        .order_by(total_expr.desc())
    )
    result = await session.execute(stmt)
    return [(row[0], row[1]) for row in result.all()]


async def get_last_transactions(
    session: AsyncSession,
    user_id: int,
    limit: int = 5,
) -> list[Transaction]:
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.category))
        .where(Transaction.user_id == user_id)
        .order_by(Transaction.id.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(reversed(result.scalars().all()))


async def get_transaction_by_id(
    session: AsyncSession,
    user_id: int,
    tx_id: int,
) -> Transaction | None:
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.category))
        .where(
            Transaction.id == tx_id,
            Transaction.user_id == user_id,
        )
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def delete_transaction(
    session: AsyncSession,
    user_id: int,
    tx_id: int,
) -> bool:
    tx = await get_transaction_by_id(session, user_id, tx_id)
    if tx is None:
        return False
    await session.delete(tx)
    return True


async def update_transaction_amount(
    session: AsyncSession,
    user_id: int,
    tx_id: int,
    new_amount: Decimal,
) -> bool:
    tx = await get_transaction_by_id(session, user_id, tx_id)
    if tx is None:
        return False
    tx.amount = new_amount
    return True


async def update_transaction_category(
    session: AsyncSession,
    user_id: int,
    tx_id: int,
    new_category_id: int,
) -> bool:
    tx = await get_transaction_by_id(session, user_id, tx_id)
    if tx is None:
        return False

    stmt = select(Category).where(
        Category.id == new_category_id,
        Category.user_id == user_id,
    )
    result = await session.execute(stmt)
    category = result.scalar_one_or_none()
    if category is None:
        return False

    tx.category_id = category.id
    tx.transaction_type = category.transaction_type
    return True
