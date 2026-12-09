
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.accounts import router as accounts_router
from app.api.vault import router as vault_router
from app.core.database_manager import DatabaseManager
from app.core.key_manager import KeyManager


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create one shared vault manager, initially locked.
    key_manager = KeyManager()
    database_manager = DatabaseManager(key_manager)

    app.state.key_manager = key_manager
    app.state.database_manager = database_manager

    try:
        yield
    finally:
        # Close the database and clear the key during shutdown.
        if key_manager.is_unlocked:
            database_manager.lock()
        else:
            database_manager.close()


app = FastAPI(
    title="AegisVault API",
    description="Backend API for AegisVault personal finance and secure document management.",
    version="2.0.0",
    lifespan=lifespan,
)

app.include_router(accounts_router)
app.include_router(vault_router)


@app.get("/")
def root():
    return {
        "application": "AegisVault",
        "version": "2.0.0",
        "message": "AegisVault backend is running.",
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": "AegisVault",
        "version": "2.0.0",
    }
