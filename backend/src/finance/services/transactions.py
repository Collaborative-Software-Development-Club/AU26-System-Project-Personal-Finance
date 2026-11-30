import secrets
from datetime import date
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from finance.models.transaction import Transaction
from finance.repositories import accounts as accounts_repository
from finance.repositories import transactions as transactions_repository
from finance.services.accounts import AccountNotFoundError


class TransactionNotFoundError(Exception):
    pass


async def list_transactions(db: AsyncSession, user_id: int) -> list[Transaction]:
    return await transactions_repository.list_for_user(db, user_id)


async def list_account_transactions(
    db: AsyncSession,
    user_id: int,
    account_id: int,
) -> list[Transaction]:
    account = await accounts_repository.find_for_user(db, user_id, account_id)
    if account is None:
        raise AccountNotFoundError()
    return await transactions_repository.list_for_account(db, account.id)


async def create_transaction(
    db: AsyncSession,
    user_id: int,
    account_id: int,
    amount: Decimal,
    description: str,
    category: str,
    transaction_date: date,
    idempotency_key: str | None,
) -> Transaction:
    if idempotency_key:
        existing = await transactions_repository.find_by_idempotency_key(
            db,
            idempotency_key,
        )
        if existing is not None:
            owner = await accounts_repository.find_for_user(
                db,
                user_id,
                existing.account_id,
            )
            if owner is None:
                raise TransactionNotFoundError()
            return existing

    account = await accounts_repository.find_for_user(db, user_id, account_id)
    if account is None:
        raise AccountNotFoundError()

    txn = await transactions_repository.add(
        db,
        idempotency_key or secrets.token_urlsafe(16),
        account_id,
        amount,
        description,
        category,
        transaction_date,
    )
    account.balance += amount
    await db.commit()
    return txn


async def update_transaction(
    db: AsyncSession,
    user_id: int,
    txn_id: int,
    account_id: int,
    amount: Decimal,
    description: str,
    category: str,
    transaction_date: date,
) -> Transaction:
    txn = await transactions_repository.find_by_id(db, txn_id)
    old_account = None
    if txn is not None:
        old_account = await accounts_repository.find_for_user(
            db,
            user_id,
            txn.account_id,
        )
    if txn is None or old_account is None:
        raise TransactionNotFoundError()

    new_account = await accounts_repository.find_for_user(db, user_id, account_id)
    if new_account is None:
        raise AccountNotFoundError()

    old_account.balance -= txn.amount
    new_account.balance += amount
    txn.account_id = account_id
    txn.amount = amount
    txn.description = description
    txn.category = category
    txn.transaction_date = transaction_date
    await db.commit()
    return txn


async def delete_transaction(db: AsyncSession, user_id: int, txn_id: int) -> None:
    txn = await transactions_repository.find_by_id(db, txn_id)
    account = None
    if txn is not None:
        account = await accounts_repository.find_for_user(
            db,
            user_id,
            txn.account_id,
        )
    if txn is None or account is None:
        raise TransactionNotFoundError()

    account.balance -= txn.amount
    await transactions_repository.delete(db, txn)
    await db.commit()
