from pydantic import BaseModel, Field, EmailStr


class User(BaseModel):
    id: int | None = Field(default=None, description="Auto-increment ID")
    name: str = Field(..., min_length=3, description="User name, at least 3 characters, ... required field")
    email: EmailStr = Field(..., description="Valid email address, ... required field")
    balance: float = Field(default=0.0, ge=0.0, description="Balance, non-negative, greater than or equal to(ge)")
