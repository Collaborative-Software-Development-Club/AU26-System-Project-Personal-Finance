from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from finance.models.account import Account
from finance.repositories import accounts as accounts_repository
from finance.repositories import transactions as transactions_repository


class AccountNotFoundError(Exception):
    pass


class AccountHasTransactionsError(Exception):
    pass


async def list_accounts(db: AsyncSession, user_id: int) -> list[Account]:
    return await accounts_repository.list_for_user(db, user_id)


async def create_account(
    db: AsyncSession,
    user_id: int,
    name: str,
    account_type: str,
    balance: Decimal,
) -> Account:
    account = await accounts_repository.add(
        db,
        user_id,
        name,
        account_type,
        balance,
    )
    await db.commit()
    return account


async def delete_account(db: AsyncSession, user_id: int, account_id: int) -> None:
    account = await accounts_repository.find_for_user(db, user_id, account_id)
    if account is None:
        raise AccountNotFoundError()
    if await transactions_repository.account_has_any(db, account.id):
        raise AccountHasTransactionsError()
    await accounts_repository.delete(db, account)
    await db.commit()
