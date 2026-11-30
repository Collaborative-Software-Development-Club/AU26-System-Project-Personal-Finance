from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from finance.models.account import Account
from finance.models.transaction import Transaction


async def list_for_user(db: AsyncSession, user_id: int) -> list[Transaction]:
    statement = (
        select(Transaction)
        .join(Account, Transaction.account_id == Account.id)
        .where(Account.user_id == user_id)
    )
    rows = await db.scalars(statement)
    return list(rows)


async def list_for_account(db: AsyncSession, account_id: int) -> list[Transaction]:
    statement = (
        select(Transaction)
        .where(Transaction.account_id == account_id)
        .order_by(Transaction.transaction_date.desc())
    )
    rows = await db.scalars(statement)
    return list(rows)


async def find_by_id(db: AsyncSession, txn_id: int) -> Transaction | None:
    return await db.get(Transaction, txn_id)


async def find_by_idempotency_key(
    db: AsyncSession,
    idempotency_key: str,
) -> Transaction | None:
    return await db.scalar(
        select(Transaction).where(Transaction.idempotency_key == idempotency_key)
    )


async def account_has_any(db: AsyncSession, account_id: int) -> bool:
    txn_id = await db.scalar(
        select(Transaction.id).where(Transaction.account_id == account_id).limit(1)
    )
    return txn_id is not None


async def add(
    db: AsyncSession,
    idempotency_key: str,
    account_id: int,
    amount: Decimal,
    description: str,
    category: str | None,
    transaction_date: date,
    created_at: datetime | None = None,
) -> Transaction:
    txn = Transaction(
        idempotency_key=idempotency_key,
        account_id=account_id,
        amount=amount,
        description=description,
        category=category,
        transaction_date=transaction_date,
    )
    if created_at is not None:
        txn.created_at = created_at
    db.add(txn)
    await db.flush()
    return txn


async def delete(db: AsyncSession, txn: Transaction) -> None:
    await db.delete(txn)
