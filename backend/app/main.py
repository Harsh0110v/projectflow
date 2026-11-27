from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="ProjectFlow API",
    description="Backend API for ProjectFlow",
    version="0.1.0"
)

# Allowed frontend origins during local development
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Content-Type"]
)


@app.get("/")
def home():
    return {"message": "Welcome to ProjectFlow API"}


@app.get("/health")
def health_check():
    return {"status": "ok"}