from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    """Registration, open to everybody: no field here may give rights."""

    username: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=1, max_length=128)
    first_name: str | None = Field(default=None, max_length=150)
    last_name: str | None = Field(default=None, max_length=150)
    email: str | None = Field(default=None, max_length=254)


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    username: str | None = Field(default=None, min_length=1, max_length=150)
    password: str | None = Field(default=None, max_length=128)
    first_name: str | None = Field(default=None, max_length=150)
    last_name: str | None = Field(default=None, max_length=150)
    email: str | None = Field(default=None, max_length=254)
    # Only a superuser may change these three, see api/users.py
    is_staff: bool | None = None
    is_superuser: bool | None = None
    is_active: bool | None = None


class UserOut(BaseModel):
    id: int
    last_login: str | None = None
    is_superuser: bool
    username: str
    first_name: str
    last_name: str
    email: str
    is_staff: bool
    is_active: bool
    date_joined: str | None = None
