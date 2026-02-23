from pydantic import BaseModel, Field, computed_field


class Booking(BaseModel):
    id: int | None = Field(default=None, description="Auto-increment ID")
    user_id: int
    car_id: int
    start_time: str
    duration_hours: int = Field(..., gt=0, description="Required, greater than(gt)")
    rate_per_hour: float = Field(default=None, gt=0, description="Rental rate per hour, must be > 0")

    # auto compute field
    @computed_field
    @property
    def total_cost(self) -> float:
        return float(self.duration_hours * self.rate_per_hour)

