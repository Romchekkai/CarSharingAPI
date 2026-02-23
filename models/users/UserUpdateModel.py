from pydantic import BaseModel, Field, EmailStr


class UserUpdateModel(BaseModel):
    name: str | None = Field(None, min_length=3)
    email: EmailStr | None = None
    balance: float | None = Field(None, ge=0.0)
