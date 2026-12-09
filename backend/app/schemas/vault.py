
from pydantic import BaseModel, Field, SecretStr


class VaultInitializeRequest(BaseModel):
    password: SecretStr


class VaultInitializeResponse(BaseModel):
    message: str
    recovery_key: str
    initialized: bool
    recovery_key_confirmed: bool


class VaultConfirmRecoveryRequest(BaseModel):
    recovery_key: SecretStr
    confirmation: SecretStr


class VaultConfirmRecoveryResponse(BaseModel):
    message: str
    recovery_key_confirmed: bool


class VaultCompleteSetupRequest(BaseModel):
    password: SecretStr


class VaultUnlockRequest(BaseModel):
    password: SecretStr


class VaultStatusResponse(BaseModel):
    initialized: bool
    unlocked: bool
    recovery_key_confirmed: bool
    database_initialized: bool


class VaultUnlockResponse(BaseModel):
    message: str
    unlocked: bool
