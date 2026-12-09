
from fastapi import APIRouter, HTTPException, Request, status

from app.repositories.account_repository import AccountRepository
from app.schemas.account import (
    AccountCreate,
    AccountResponse,
    AccountUpdate,
)

router = APIRouter(prefix="/api/accounts", tags=["Accounts"])


def get_repository(request: Request) -> AccountRepository:
    database_manager = request.app.state.database_manager

    if not database_manager.is_open:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Vault is locked. Unlock the vault first.",
        )

    return AccountRepository(database_manager)


@router.get("", response_model=list[AccountResponse])
def list_accounts(request: Request, active_only: bool = False):
    repository = get_repository(request)
    return repository.list_accounts(active_only=active_only)


@router.post(
    "",
    response_model=AccountResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_account(data: AccountCreate, request: Request):
    repository = get_repository(request)

    try:
        return repository.create(**data.model_dump())
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error


@router.get("/{account_id}", response_model=AccountResponse)
def get_account(account_id: str, request: Request):
    repository = get_repository(request)
    account = repository.get_by_id(account_id)

    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found.",
        )

    return account


@router.patch("/{account_id}", response_model=AccountResponse)
def update_account(
    account_id: str,
    data: AccountUpdate,
    request: Request,
):
    repository = get_repository(request)
    updates = data.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided.",
        )

    if any(value is None for value in updates.values()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fields cannot be null, except institution.",
        )

    try:
        account = repository.update(account_id, **updates)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    if account is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found.",
        )

    return account
