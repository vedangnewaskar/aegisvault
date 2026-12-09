
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


AccountType = Literal[
    "bank",
    "savings",
    "cash",
    "brokerage",
    "credit_card",
]


class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    account_type: AccountType
    institution: str | None = Field(default=None, max_length=150)
    currency_code: str = Field(
        default="INR",
        pattern=r"^[A-Za-z]{3}$",
    )


class AccountUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    account_type: AccountType | None = None
    institution: str | None = Field(default=None, max_length=150)
    currency_code: str | None = Field(
        default=None,
        pattern=r"^[A-Za-z]{3}$",
    )
    is_active: bool | None = None


class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    account_type: str
    institution: str | None
    currency_code: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
