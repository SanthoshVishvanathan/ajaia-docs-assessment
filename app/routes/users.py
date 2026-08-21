from fastapi import APIRouter, Depends
from app.database import get_db
from app.services.auth_service import get_current_user
from typing import List

router = APIRouter(prefix="/api/users", tags=["Users"])

@router.get("")
def list_users():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users ORDER BY name ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user