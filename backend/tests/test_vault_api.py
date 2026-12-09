
import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.core.database_manager import DatabaseManager as RealDatabaseManager


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_path = tmp_path / "test-aegisvault.db"
    metadata_path = tmp_path / "vault.json"

    monkeypatch.setattr(
        main,
        "DatabaseManager",
        lambda key_manager: RealDatabaseManager(
            key_manager,
            database_path=database_path,
        ),
    )
    monkeypatch.setattr(
        main.app.state,
        "vault_metadata_path",
        metadata_path,
        raising=False,
    )

    with TestClient(main.app) as test_client:
        yield test_client


def test_vault_setup_and_unlock_lifecycle(client):
    # A new installation starts uninitialized and locked.
    response = client.get("/api/vault/status")
    assert response.status_code == 200
    assert response.json() == {
        "initialized": False,
        "unlocked": False,
        "recovery_key_confirmed": False,
        "database_initialized": False,
    }

    # Accounts must remain inaccessible while locked.
    response = client.get("/api/accounts")
    assert response.status_code == 423

    # Initialize the vault.
    response = client.post(
        "/api/vault/initialize",
        json={"password": "StrongTestPassword123!"},
    )
    assert response.status_code == 201

    recovery_key = response.json()["recovery_key"]
    assert recovery_key

    # Initialization alone must not unlock the vault.
    assert client.get("/api/vault/status").json()["unlocked"] is False

    # Confirm the recovery key.
    response = client.post(
        "/api/vault/confirm-recovery",
        json={
            "recovery_key": recovery_key,
            "confirmation": recovery_key,
        },
    )
    assert response.status_code == 200
    assert response.json()["recovery_key_confirmed"] is True

    # Complete setup: unlock, create encrypted DB, run migrations.
    response = client.post(
        "/api/vault/complete-setup",
        json={"password": "StrongTestPassword123!"},
    )
    assert response.status_code == 200
    assert response.json()["unlocked"] is True

    status_data = client.get("/api/vault/status").json()
    assert status_data["initialized"] is True
    assert status_data["unlocked"] is True
    assert status_data["recovery_key_confirmed"] is True
    assert status_data["database_initialized"] is True

    # Account API should now be accessible.
    response = client.post(
        "/api/accounts",
        json={
            "name": "Test Savings",
            "account_type": "savings",
            "institution": "Test Bank",
            "currency_code": "INR",
        },
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Test Savings"

    # Lock the vault.
    response = client.post("/api/vault/lock")
    assert response.status_code == 200
    assert response.json()["unlocked"] is False

    assert client.get("/api/accounts").status_code == 423

    # Normal unlock must work after setup is complete.
    response = client.post(
        "/api/vault/unlock",
        json={"password": "StrongTestPassword123!"},
    )
    assert response.status_code == 200
    assert response.json()["unlocked"] is True

    assert client.get("/api/accounts").status_code == 200


def test_recovery_confirmation_is_required_before_setup(client):
    response = client.post(
        "/api/vault/initialize",
        json={"password": "StrongTestPassword123!"},
    )
    assert response.status_code == 201

    response = client.post(
        "/api/vault/complete-setup",
        json={"password": "StrongTestPassword123!"},
    )
    assert response.status_code == 409


def test_invalid_recovery_key_cannot_be_confirmed(client):
    response = client.post(
        "/api/vault/initialize",
        json={"password": "StrongTestPassword123!"},
    )
    assert response.status_code == 201

    recovery_key = response.json()["recovery_key"]

    response = client.post(
        "/api/vault/confirm-recovery",
        json={
            "recovery_key": recovery_key,
            "confirmation": "INVALID-RECOVERY-KEY",
        },
    )
    assert response.status_code == 400

    status_data = client.get("/api/vault/status").json()
    assert status_data["recovery_key_confirmed"] is False


def test_normal_unlock_is_blocked_before_setup_completion(client):
    client.post(
        "/api/vault/initialize",
        json={"password": "StrongTestPassword123!"},
    )

    response = client.post(
        "/api/vault/unlock",
        json={"password": "StrongTestPassword123!"},
    )

    assert response.status_code == 423


def test_existing_vault_cannot_be_overwritten(client):
    first = client.post(
        "/api/vault/initialize",
        json={"password": "StrongTestPassword123!"},
    )
    assert first.status_code == 201

    second = client.post(
        "/api/vault/initialize",
        json={"password": "AnotherPassword123!"},
    )
    assert second.status_code == 409
