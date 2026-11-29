from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.github import router as github_router
app=FastAPI()
app.include_router(github_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
app.include_router(github_router)
@app.get("/")
def read_root():
    return {"message": "Hello World"}

@app.get("/health")
def read_health():
    return {"status": "healthy"}
