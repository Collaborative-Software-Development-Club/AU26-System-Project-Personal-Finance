from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from finance.api.dependencies import get_current_user
from finance.db.session import get_db
from finance.models.account import Account
from finance.models.user import User
from finance.schemas.accounts import AccountRequest, AccountResponse
from finance.services import accounts as accounts_service

router = APIRouter(tags=["accounts"])


@router.get("/accounts", response_model=list[AccountResponse])
async def list_accounts(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Account]:
    return await accounts_service.list_accounts(db, user.id)


@router.post("/accounts", response_model=AccountResponse, status_code=201)
async def create_account(
    body: AccountRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Account:
    return await accounts_service.create_account(
        db,
        user.id,
        body.name,
        body.account_type,
        body.balance,
    )


@router.delete("/accounts/{account_id}", status_code=204)
async def delete_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    try:
        await accounts_service.delete_account(db, user.id, account_id)
    except accounts_service.AccountNotFoundError:
        raise HTTPException(status_code=404, detail="Account not found") from None
    except accounts_service.AccountHasTransactionsError:
        raise HTTPException(
            status_code=409,
            detail="Account has transactions",
        ) from None
