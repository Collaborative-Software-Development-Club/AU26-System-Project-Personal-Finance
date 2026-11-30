from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from finance.models.constants import NAME_MAX_LENGTH


class AccountRequest(BaseModel):
    name: str = Field(min_length=1, max_length=NAME_MAX_LENGTH)
    account_type: str = Field(min_length=1, max_length=200)
    balance: Decimal = Decimal(0)


class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    account_type: str
    balance: Decimal
