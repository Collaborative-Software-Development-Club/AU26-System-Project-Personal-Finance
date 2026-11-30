from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from finance.models.account import Account


async def list_for_user(db: AsyncSession, user_id: int) -> list[Account]:
    rows = await db.scalars(select(Account).where(Account.user_id == user_id))
    return list(rows)


async def find_for_user(
    db: AsyncSession,
    user_id: int,
    account_id: int,
) -> Account | None:
    account = await db.get(Account, account_id)
    if account is None or account.user_id != user_id:
        return None
    return account


async def add(
    db: AsyncSession,
    user_id: int,
    name: str,
    account_type: str,
    balance: Decimal,
) -> Account:
    account = Account(
        user_id=user_id,
        name=name,
        account_type=account_type,
        balance=balance,
    )
    db.add(account)
    await db.flush()
    return account


async def delete(db: AsyncSession, account: Account) -> None:
    await db.delete(account)
