from fastapi import FastAPI
import logging
from routers import users, cars, bookings

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

app = FastAPI(
    title="Car Sharing API",
    description="Simple car sharing service with JSON file storage",
    version="1.0.0"
)

app.include_router(users.router)
app.include_router(cars.router)
app.include_router(bookings.router)


@app.get("/", tags=["root"])
async def root():
    return {"message": "Car Sharing API. See /docs for documentation."}
