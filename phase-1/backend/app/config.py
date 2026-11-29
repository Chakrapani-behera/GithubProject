import os
from dotenv import load_dotenv
load_dotenv()
GITHUB_CLIENT_ID=os.getenv("GITHUB_CLIENT_ID")
GITHUB_APP_ID=os.getenv("GITHUB_APP_ID")
GITHUB_CLIENT_SECRET=os.getenv("GITHUB_CLIENT_SECRET")
GITHUB_CALLBACK_URL=os.getenv("GITHUB_CALLBACK_URL")
FRONTEND_URL=os.getenv("FRONTEND_URL")