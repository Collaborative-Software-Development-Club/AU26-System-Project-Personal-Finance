from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from finance.api.dependencies import get_current_user
from finance.db.session import get_db
from finance.models.transaction import Transaction
from finance.models.user import User
from finance.schemas.transactions import TransactionRequest, TransactionResponse
from finance.services import accounts as accounts_service
from finance.services import transactions as transactions_service

router = APIRouter(tags=["transactions"])


@router.get("/transactions", response_model=list[TransactionResponse])
async def list_transactions(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Transaction]:
    return await transactions_service.list_transactions(db, user.id)


@router.get(
    "/accounts/{account_id}/transactions",
    response_model=list[TransactionResponse],
)
async def account_transactions(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Transaction]:
    try:
        return await transactions_service.list_account_transactions(
            db,
            user.id,
            account_id,
        )
    except accounts_service.AccountNotFoundError:
        raise HTTPException(status_code=404, detail="Account not found") from None


@router.post("/transactions", response_model=TransactionResponse, status_code=201)
async def create_transaction(
    body: TransactionRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None),
) -> Transaction:
    try:
        return await transactions_service.create_transaction(
            db,
            user.id,
            body.account_id,
            body.amount,
            body.description,
            body.category,
            body.transaction_date,
            idempotency_key,
        )
    except accounts_service.AccountNotFoundError:
        raise HTTPException(status_code=404, detail="Account not found") from None
    except transactions_service.TransactionNotFoundError:
        raise HTTPException(status_code=404, detail="Transaction not found") from None


@router.put("/transactions/{txn_id}", response_model=TransactionResponse)
async def update_transaction(
    txn_id: int,
    body: TransactionRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Transaction:
    try:
        return await transactions_service.update_transaction(
            db,
            user.id,
            txn_id,
            body.account_id,
            body.amount,
            body.description,
            body.category,
            body.transaction_date,
        )
    except accounts_service.AccountNotFoundError:
        raise HTTPException(status_code=404, detail="Account not found") from None
    except transactions_service.TransactionNotFoundError:
        raise HTTPException(status_code=404, detail="Transaction not found") from None


@router.delete("/transactions/{txn_id}", status_code=204)
async def delete_transaction(
    txn_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    try:
        await transactions_service.delete_transaction(db, user.id, txn_id)
    except transactions_service.TransactionNotFoundError:
        raise HTTPException(status_code=404, detail="Transaction not found") from None
