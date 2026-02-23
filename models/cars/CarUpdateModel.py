from pydantic import BaseModel, Field


class CarUpdateModel(BaseModel):
    model: str | None = None
    location: str | None = None
    rate_per_hour: float | None = Field(None, gt=0.0)
    available: bool | None = None
