from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router

app = FastAPI(
    title="Insurance Intelligence Tool",
    description="RAG-powered competitive intelligence tool for insurance agents and managers",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "https://mobiassist.in",
        "http://mobiassist.in",
        "https://www.mobiassist.in",
        "http://www.mobiassist.in",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/")
async def root():
    return {"message": "Insurance Intelligence Tool API", "status": "running"}
