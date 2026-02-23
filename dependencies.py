from fastapi import HTTPException, Header
from DAL.storage import Storage
from BLL.services.user_service import UserService
from BLL.services.car_service import CarService
from BLL.services.booking_service import BookingService

API_KEY = "secret123"


async def verify_api_key(x_api_key: str | None = Header(None, alias="X-API-Key")):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")
    return x_api_key


_users_storage_path = "./DAL/data/users.json"
_cars_storage_path = "./DAL/data/cars.json"
_bookings_storage_path = "./DAL/data/bookings.json"

# Инициализация хранилищ
_users_storage = Storage(_users_storage_path)
_car_storage = Storage(_cars_storage_path)
_booking_storage = Storage(_bookings_storage_path)

# Инициализация сервисов
_booking_service = BookingService(_booking_storage, _users_storage, _car_storage)
_user_service: UserService = UserService(_users_storage, _booking_service)
_car_service: CarService = CarService(_car_storage, _booking_service)


def get_user_service() -> UserService:
    return _user_service


def get_car_service() -> CarService:
    return _car_service


def get_booking_service() -> BookingService:
    return _booking_service
