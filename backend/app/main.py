from fastapi import FastAPI

app = FastAPI(
    title="ReconLens",
    description="AI-powered settlement intelligence and reconciliation platform",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "ReconLens",
        "version": "0.1.0",
    }