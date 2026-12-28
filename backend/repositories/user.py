from typing import Any

import psycopg

from core.security import hash_password
from core.utils import dt
from schemas.user import UserCreate, UserUpdate


class UserRepository:
    def __init__(self, conn: psycopg.AsyncConnection) -> None:
        self.conn = conn

    def _serialize(self, row: tuple) -> dict[str, Any]:
        return {
            "id": row[0],
            "last_login": dt(row[1]),
            "is_superuser": bool(row[2]),
            "username": row[3],
            "first_name": row[4],
            "last_name": row[5],
            "email": row[6],
            "is_staff": bool(row[7]),
            "is_active": bool(row[8]),
            "date_joined": dt(row[9]),
        }

    async def create(self, data: UserCreate) -> dict[str, Any]:
        hashed = await hash_password(data.password)
        async with self.conn.cursor() as cur:
            await cur.execute(
                """
                INSERT INTO auth_user (
                    password, last_login, is_superuser, username, first_name,
                    last_name, email, is_staff, is_active, date_joined
                )
                VALUES (%s, NULL, FALSE, %s, %s, %s, %s, FALSE, TRUE, NOW())
                RETURNING id, last_login, is_superuser, username, first_name,
                          last_name, email, is_staff, is_active, date_joined
                """,
                (
                    hashed,
                    data.username,
                    data.first_name or "",
                    data.last_name or "",
                    data.email or "",
                ),
            )
            row = await cur.fetchone()
        await self.conn.commit()
        return self._serialize(row)

    async def get_by_id(self, user_id: int) -> dict[str, Any] | None:
        async with self.conn.cursor() as cur:
            await cur.execute(
                """
                SELECT id, last_login, is_superuser, username, first_name,
                       last_name, email, is_staff, is_active, date_joined
                FROM auth_user WHERE id = %s
                """,
                (user_id,),
            )
            row = await cur.fetchone()
        return self._serialize(row) if row else None

    async def update(self, user_id: int, data: UserUpdate) -> dict[str, Any] | None:
        field_map = {
            "username": "username", "first_name": "first_name", "last_name": "last_name",
            "email": "email", "is_staff": "is_staff", "is_superuser": "is_superuser",
            "is_active": "is_active",
        }
        update_fields: list[str] = []
        params: list[Any] = []
        for key, column in field_map.items():
            value = getattr(data, key)
            if value is not None:
                update_fields.append(f"{column} = %s")
                params.append(value)
        if data.password:
            update_fields.append("password = %s")
            params.append(await hash_password(data.password))

        async with self.conn.cursor() as cur:
            await cur.execute("SELECT id FROM auth_user WHERE id = %s", (user_id,))
            if not await cur.fetchone():
                return None
            if update_fields:
                await cur.execute(
                    f"UPDATE auth_user SET {', '.join(update_fields)} WHERE id = %s",
                    params + [user_id],
                )
                if data.password:
                    # Whoever knew the old password is signed out
                    await cur.execute("DELETE FROM authtoken_token WHERE user_id = %s", (user_id,))
                await self.conn.commit()
            await cur.execute(
                """
                SELECT id, last_login, is_superuser, username, first_name,
                       last_name, email, is_staff, is_active, date_joined
                FROM auth_user WHERE id = %s
                """,
                (user_id,),
            )
            row = await cur.fetchone()
        return self._serialize(row) if row else None
