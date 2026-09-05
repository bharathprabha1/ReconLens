from fastapi import FastAPI

from app.api.routes import router


app = FastAPI(
    title="ReconLens API",
    description="Financial reconciliation and transaction matching API",
    version="0.1.0",
)

app.include_router(router)
