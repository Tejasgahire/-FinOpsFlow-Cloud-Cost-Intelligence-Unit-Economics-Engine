from fastapi import FastAPI, HTTPException
from backend.app.routes.analytics_routes import router as analytics_router
from database.duckdb_manager import DuckDBManager
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(
    title="FinOpsFlow API",
    description="Cloud Cost Intelligence & Unit Economics Engine",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
    try:
        with DuckDBManager() as db:
            db.fetch_all("SELECT 1")

        return {
            "status": "healthy",
            "service": "FinOpsFlow Backend",
            "database": "connected"
        }

    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable"
        ) from exc


app.include_router(analytics_router)