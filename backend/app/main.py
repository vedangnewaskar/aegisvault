from fastapi import FastAPI

app = FastAPI(
    title="AegisVault API",
    description="Backend API for AegisVault personal finance and secure document management.",
    version="2.0.0",
)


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
