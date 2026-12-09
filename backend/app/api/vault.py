
from fastapi import APIRouter, HTTPException, Request, status

from app.core.migration_runner import upgrade_database
from app.schemas.vault import (
    VaultCompleteSetupRequest,
    VaultConfirmRecoveryRequest,
    VaultConfirmRecoveryResponse,
    VaultInitializeRequest,
    VaultInitializeResponse,
    VaultStatusResponse,
    VaultUnlockRequest,
    VaultUnlockResponse,
)
from app.services.vault_service import (
    confirm_recovery_key,
    get_vault_metadata_status,
    initialize_vault,
    mark_database_initialized,
    unlock_vault,
)

router = APIRouter(prefix="/api/vault", tags=["Vault"])


def _metadata_path(request: Request):
    """Allow tests to inject an isolated metadata path."""
    return getattr(request.app.state, "vault_metadata_path", None)


def _setup_status(request: Request) -> dict:
    try:
        return get_vault_metadata_status(_metadata_path(request))
    except (OSError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not read vault metadata.",
        ) from error


def _require_database_closed(request: Request):
    database_manager = request.app.state.database_manager
    key_manager = request.app.state.key_manager

    if key_manager.is_unlocked or database_manager.is_open:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Lock the vault before performing this operation.",
        )


@router.get("/status", response_model=VaultStatusResponse)
def vault_status(request: Request):
    metadata = _setup_status(request)
    key_manager = request.app.state.key_manager
    database_manager = request.app.state.database_manager

    return VaultStatusResponse(
        **metadata,
        unlocked=key_manager.is_unlocked and database_manager.is_open,
    )


@router.post(
    "/initialize",
    response_model=VaultInitializeResponse,
    status_code=status.HTTP_201_CREATED,
)
def initialize(data: VaultInitializeRequest, request: Request):
    _require_database_closed(request)

    try:
        recovery_key = initialize_vault(
            data.password.get_secret_value(),
            metadata_path=_metadata_path(request),
        )
    except FileExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A vault already exists. Continue its setup or unlock it.",
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    return VaultInitializeResponse(
        message="Vault initialized. Save your recovery key securely.",
        recovery_key=recovery_key,
        initialized=True,
        recovery_key_confirmed=False,
    )


@router.post(
    "/confirm-recovery",
    response_model=VaultConfirmRecoveryResponse,
)
def confirm_recovery(
    data: VaultConfirmRecoveryRequest,
    request: Request,
):
    _require_database_closed(request)

    metadata = _setup_status(request)

    if not metadata["initialized"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Initialize the vault first.",
        )

    try:
        confirmed = confirm_recovery_key(
            data.recovery_key.get_secret_value(),
            data.confirmation.get_secret_value(),
            metadata_path=_metadata_path(request),
        )
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    if not confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Recovery key is invalid or the confirmation does not match.",
        )

    return VaultConfirmRecoveryResponse(
        message="Recovery key confirmed successfully.",
        recovery_key_confirmed=True,
    )


@router.post("/complete-setup", response_model=VaultUnlockResponse)
def complete_setup(
    data: VaultCompleteSetupRequest,
    request: Request,
):
    _require_database_closed(request)

    metadata = _setup_status(request)

    if not metadata["initialized"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Initialize the vault first.",
        )

    if not metadata["recovery_key_confirmed"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Confirm your recovery key before completing setup.",
        )

    if metadata["database_initialized"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Vault setup is already complete. Use the unlock endpoint.",
        )

    key_manager = request.app.state.key_manager
    database_manager = request.app.state.database_manager

    try:
        unlock_vault(
            data.password.get_secret_value(),
            key_manager,
            metadata_path=_metadata_path(request),
        )
        database_manager.open()
        upgrade_database(database_manager)
        mark_database_initialized(_metadata_path(request))

    except FileNotFoundError as error:
        if key_manager.is_unlocked:
            database_manager.lock()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vault metadata could not be found.",
        ) from error

    except ValueError as error:
        if key_manager.is_unlocked:
            database_manager.lock()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        ) from error

    except Exception as error:
        if key_manager.is_unlocked:
            database_manager.lock()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Vault setup could not be completed. You can safely retry setup.",
        ) from error

    return VaultUnlockResponse(
        message="Vault setup completed successfully.",
        unlocked=True,
    )


@router.post("/unlock", response_model=VaultUnlockResponse)
def unlock(data: VaultUnlockRequest, request: Request):
    _require_database_closed(request)

    metadata = _setup_status(request)

    if not metadata["initialized"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Initialize the vault first.",
        )

    if not metadata["recovery_key_confirmed"]:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Confirm your recovery key before unlocking.",
        )

    if not metadata["database_initialized"]:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Complete vault setup before unlocking.",
        )

    key_manager = request.app.state.key_manager
    database_manager = request.app.state.database_manager

    try:
        unlock_vault(
            data.password.get_secret_value(),
            key_manager,
            metadata_path=_metadata_path(request),
        )
        database_manager.open()

    except FileNotFoundError as error:
        if key_manager.is_unlocked:
            database_manager.lock()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vault metadata could not be found.",
        ) from error

    except ValueError as error:
        if key_manager.is_unlocked:
            database_manager.lock()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        ) from error

    except Exception as error:
        if key_manager.is_unlocked:
            database_manager.lock()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not open the encrypted database.",
        ) from error

    return VaultUnlockResponse(
        message="Vault unlocked successfully.",
        unlocked=True,
    )


@router.post("/lock")
def lock(request: Request):
    database_manager = request.app.state.database_manager
    key_manager = request.app.state.key_manager

    if key_manager.is_unlocked or database_manager.is_open:
        database_manager.lock()

    return {"message": "Vault locked successfully.", "unlocked": False}
