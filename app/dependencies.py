import os

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request
from supabase import AsyncClient, acreate_client

load_dotenv()

_db: AsyncClient = None
_storage: AsyncClient = None

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")


async def database():
    global _db
    if _db is not None:
        return _db

    _db = await acreate_client(
        SUPABASE_URL,
        SUPABASE_ANON_KEY,
    )

    return _db


async def storage():
    global _storage
    if _storage is not None:
        return _storage

    _storage = await acreate_client(
        SUPABASE_URL,
        SUPABASE_SERVICE_ROLE_KEY,
    )

    return _storage


async def verify_token(request: Request, db=Depends(database)):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401, detail="Authorization header missing or invalid"
        )
    token = auth_header.split(" ")[1]
    try:
        response = await db.auth.get_user(token)
        user_data = response.user
        if not user_data:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        return {
            "id": user_data.id,
            "email": user_data.email,
            "role": user_data.role,
            "app_metadata": user_data.app_metadata,
            "user_metadata": user_data.user_metadata,
            "created_at": user_data.created_at,
            "aud": user_data.aud,
        }
    except Exception as e:
        raise HTTPException(
            status_code=401, detail=f"Token verification failed: {str(e)}"
        )
