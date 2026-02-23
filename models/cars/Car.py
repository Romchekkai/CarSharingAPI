from pydantic import BaseModel, Field


class Car(BaseModel):
    id: int | None = Field(default=None, description="Auto-increment ID")
    model: str = Field(..., description="Car model, required")
    location: str = Field(..., description="Current location, required")
    rate_per_hour: float = Field(..., gt=0, description="Rental rate per hour, must be > 0")
    available: bool = Field(default=True, description="Availability status, defaults to True")
