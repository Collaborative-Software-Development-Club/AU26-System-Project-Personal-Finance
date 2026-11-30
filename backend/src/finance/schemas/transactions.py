from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from finance.models.constants import DESCRIPTION_MAX_LENGTH


class TransactionRequest(BaseModel):
    account_id: int
    amount: Decimal
    description: str = Field(min_length=1, max_length=DESCRIPTION_MAX_LENGTH)
    category: str = Field(max_length=200)
    transaction_date: date


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_id: int
    amount: Decimal
    description: str
    category: str
    transaction_date: date
