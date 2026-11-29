from fastapi import APIRouter,HTTPException,Request
from fastapi.responses import RedirectResponse
from git import GitCommandError, Repo
import httpx
from pydantic import BaseModel
import re
import os
class CloneRepositoryRequest(BaseModel):
    full_name: str
from app.config import (
GITHUB_CLIENT_ID,
GITHUB_CLIENT_SECRET,
GITHUB_CALLBACK_URL,
FRONTEND_URL
)
router=APIRouter(
    prefix="/api/github",
    tags=["Github"]
)

@router.get("/login")
async def github_login():
    github_url = (
        "https://github.com/login/oauth/authorize"
        f"?client_id={GITHUB_CLIENT_ID}"
        f"&redirect_uri={GITHUB_CALLBACK_URL}"
        "&scope=read:user"
    )
    return RedirectResponse(github_url)

@router.get("/callback")
async def github_callback(code: str):
    token_url = "https://github.com/login/oauth/access_token"
    data = {
        "client_id": GITHUB_CLIENT_ID,
        "client_secret": GITHUB_CLIENT_SECRET,
        "code": code
    }
    headers = {"Accept": "application/json"}
    async with httpx.AsyncClient() as client:
        response = await client.post(token_url, data=data, headers=headers)
        response_data = response.json()
        access_token = response_data.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="Failed to obtain access token from GitHub.")
        
        # Redirect to the frontend with the access token
    response = RedirectResponse(
        f"{FRONTEND_URL}/repositories"
    )
    response.set_cookie(
        key="github_token",
        value=access_token,
        httponly=True,
        secure=False,
        samesite="lax"
    )
    return response

@router.get("/repositories")
async def get_repositories(request: Request):
    github_token = request.cookies.get("github_token")
    if not github_token:
        raise HTTPException(status_code=401, detail="GitHub token not found in cookies.")
    headers = {
        "Authorization": f"Bearer {github_token}",
        "Accept": "application/vnd.github+json"
    }
    async with httpx.AsyncClient() as client:
        response=await client.get("https://api.github.com/user/repos", headers=headers)
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail="Failed to fetch repositories from GitHub.")
    repositories=response.json()
    return [
        {
            "id": repo["id"],
            "name": repo["name"],
            "full_name": repo["full_name"],
            "private": repo["private"],
            "html_url": repo["html_url"]
        }
        for repo in repositories
    ]
@router.post("/repositories/clone")
async def clone_repository(data: CloneRepositoryRequest, req: Request):
    github_token=req.cookies.get("github_token")
    if not github_token:
        raise HTTPException(status_code=401, detail="GitHub token not found in cookies.")
    if not re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", data.full_name):
        raise HTTPException(status_code=400, detail="Invalid repository full name format. It should be 'owner/repo'.")
    owner,repo_name=data.full_name.split("/")
    workspace="workspace/repositories"
    os.makedirs(workspace, exist_ok=True)
    repo_path=os.path.join(workspace, repo_name)
    if os.path.exists(repo_path):
        raise HTTPException(status_code=400, detail=f"Repository '{data.full_name}' already exists in the workspace.")
    clone_url=(
        f"https://x-access-token:{github_token}@github.com/{data.full_name}.git"
    )
    try:
        Repo.clone_from(clone_url, repo_path)
    
    except GitCommandError  as e:
        # The core difference is that rmdir only deletes empty directories, while shutil.rmtree() recursively deletes a directory and everything inside it.
        import shutil
        shutil.rmtree(repo_path)
        raise HTTPException(status_code=400, detail=f"Failed to clone repository: {str(e)}")
    return {"message": f"Repository '{data.full_name}' cloned successfully to '{repo_path}'."}