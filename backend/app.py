
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.db.database import init_db
from backend.api.learning import router as learning_router
from backend.api.ingestion import router as ingestion_router


# 1. INITIALIZE THE DATABASE

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create database tables when the API starts
    init_db()
    yield


# 2. CREATE THE FASTAPI APP

app = FastAPI(
    title="LearnLens API",
    lifespan=lifespan,
)


# 3. CONFIGURE CORS

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 4. REGISTER API ROUTES

app.include_router(learning_router)
app.include_router(ingestion_router)


# 5. HEALTH CHECK

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "LearnLens API",
    }
