from typing import List
from models.cars.Car import Car
from DAL.storage_old import Storage
from BLL.exceptions.exceptions import CarNotFoundError, CarHasActiveBookingsError


class CarService:
    def __init__(self, storage: Storage, booking_service=None):
        # :param booking_service: для проверки активных броней
        self.storage = storage
        self.booking_service = booking_service  # для проверки активных броней

    def get_cars(self, available: bool | None = None) -> List[Car]:
        cars_data = self.storage.load()
        if available is not None:
            cars_data = [c for c in cars_data if c["available"] == available]
        return [Car(**c) for c in cars_data]

    def get_car_by_id(self, car_id: int) -> Car:
        cars_data = self.storage.load()
        car_data = next((c for c in cars_data if c["id"] == car_id), None)
        if not car_data:
            raise CarNotFoundError(f"Car with id {car_id} not found")
        return Car(**car_data)

    def create_car(self, car: Car) -> Car:
        new_id = None

        def _create(data):
            nonlocal new_id
            new_id = self.storage.get_next_id(data)
            car_data = car.model_dump()
            car_data["id"] = new_id
            data.append(car_data)
            return data

        self.storage.update(_create)

        return Car(**{**car.model_dump(), "id": new_id})

    def update_car_by_id(self, car_id: int, updated: Car) -> Car:
        def _update(data):
            for i, c in enumerate(data):
                if c["id"] == car_id:
                    updated_data = updated.model_dump()
                    updated_data["id"] = car_id
                    data[i] = updated_data
                    return data
            raise CarNotFoundError(f"Car with id {car_id} not found")

        self.storage.update(_update)
        return Car(**{**updated.model_dump(), "id": car_id})

    def delete_car_by_id(self, car_id: int) -> Car:
        # На случай если необходимо временное хранилище удаленных объектов
        deleted_car = self.get_car_by_id(car_id)
        # Проверка активных броней
        if self.booking_service:
            active_bookings = self.booking_service.get_booking_by_car_id(car_id)
            if active_bookings:
                raise CarHasActiveBookingsError(f"Car {car_id} has active bookings")

        def _delete(data):
            for i, c in enumerate(data):
                if c["id"] == car_id:
                    del data[i]
                    return data
            raise CarNotFoundError(f"Car with id {car_id} not found")

        self.storage.update(_delete)

        return deleted_car
