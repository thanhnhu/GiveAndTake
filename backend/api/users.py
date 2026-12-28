import asyncio
import psycopg
from fastapi import APIRouter, Depends, HTTPException, Response

from core.email import send_welcome_email_async
from core.rate_limit import limit_auth
from dependencies import CurrentUser, DBConn
from repositories.user import UserRepository
from schemas.user import UserCreate, UserOut, UserUpdate

router = APIRouter(tags=["Users"])

# Keep strong references to background tasks to prevent GC before completion
_background_tasks: set = set()


@router.post("/api/users/", response_model=UserOut, status_code=201, dependencies=[Depends(limit_auth)])
async def create_user(payload: UserCreate, conn: DBConn) -> UserOut:
    try:
        user = await UserRepository(conn).create(payload)
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=400, detail="A user with that username already exists.")
    if user["email"]:
        task = asyncio.create_task(send_welcome_email_async(user["email"], user["username"]))
        _background_tasks.add(task)
        task.add_done_callback(_background_tasks.discard)
    return user


@router.get("/api/users/{user_id}", response_model=UserOut)
@router.get("/api/users/{user_id}/", response_model=UserOut)
async def get_user(user_id: int, conn: DBConn, auth_user: CurrentUser) -> UserOut:
    if not (auth_user["is_staff"] or auth_user["id"] == user_id):
        raise HTTPException(status_code=403, detail="Permission denied")
    result = await UserRepository(conn).get_by_id(user_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Not found")
    return result


@router.put("/api/users/{user_id}", response_model=UserOut)
@router.put("/api/users/{user_id}/", response_model=UserOut)
@router.patch("/api/users/{user_id}", response_model=UserOut)
@router.patch("/api/users/{user_id}/", response_model=UserOut)
async def update_user(user_id: int, payload: UserUpdate, conn: DBConn, auth_user: CurrentUser) -> UserOut:
    if not (auth_user["is_staff"] or auth_user["id"] == user_id):
        raise HTTPException(status_code=403, detail="Permission denied")
    repo = UserRepository(conn)
    if not auth_user["is_superuser"]:
        # Nobody gives rights to themselves, and staff cannot take over a superuser
        payload.is_staff = payload.is_superuser = payload.is_active = None
        target = await repo.get_by_id(user_id)
        if target and target["is_superuser"]:
            raise HTTPException(status_code=403, detail="Permission denied")
    try:
        result = await repo.update(user_id, payload)
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=400, detail="A user with that username already exists.")
    if result is None:
        raise HTTPException(status_code=404, detail="Not found")
    return result


@router.delete("/api/users/{user_id}")
@router.delete("/api/users/{user_id}/")
async def delete_user(user_id: int) -> Response:
    _ = user_id
    raise HTTPException(status_code=405, detail='Method "DELETE" not allowed.')
