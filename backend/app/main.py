from fastapi import FastAPI
from backend.app.routes.analytics_routes import router as analytics_router

app = FastAPI(
    title="FinOpsFlow API",
    description="Cloud Cost Intelligence & Unit Economics Engine",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to FinOpsFlow API",
        "status": "running",
        "project": "Cloud Cost Intelligence & Unit Economics Engine"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "FinOpsFlow Backend"
    }


app.include_router(analytics_router)