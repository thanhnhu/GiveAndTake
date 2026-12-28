from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str = Field(max_length=128)


class LoginResponse(BaseModel):
    token: str
    user: str  # JSON-encoded string — matches legacy DRF shape
