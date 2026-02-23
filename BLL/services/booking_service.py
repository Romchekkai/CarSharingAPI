from typing import List, Optional
from models.users.Booking import Booking
from DAL.storage_old import Storage
from BLL.exceptions.exceptions import (
    UserNotFoundError, CarNotFoundError, CarNotAvailableError,
    InsufficientBalanceError, BookingNotFoundError
)
import logging

logger = logging.getLogger(__name__)


# Нужно ли нам хранить отмененые бронирования и завершенные? например для статистики или расчета доходов


class BookingService:
    def __init__(self, bookings_storage: Storage, users_storage: Storage, cars_storage: Storage):
        self.bookings_storage = bookings_storage
        self.users_storage = users_storage
        self.cars_storage = cars_storage

    def get_bookings(self, user_id: Optional[int] = None) -> List[Booking]:
        bookings_data = self.bookings_storage.load()
        if user_id is not None:
            bookings_data = [b for b in bookings_data if b["user_id"] == user_id]
        return [Booking(**b) for b in bookings_data]

    def get_booking_by_id(self, booking_id: int) -> Booking:
        bookings_data = self.bookings_storage.load()
        booking_data = next((b for b in bookings_data if b["id"] == booking_id), None)
        if not booking_data:
            raise BookingNotFoundError(f"Booking with id {booking_id} not found")
        return Booking(**booking_data)

    # Вернуть брони пользователя
    def get_booking_by_user_id(self, user_id: int) -> List[Booking]:
        return self.get_bookings(user_id=user_id)

    # Вернуть бронь автомобиля
    def get_booking_by_car_id(self, car_id: int) -> List[Booking]:
        bookings_data = self.bookings_storage.load()
        return [Booking(**b) for b in bookings_data if b["car_id"] == car_id]

    def create_booking(self, booking: Booking) -> Booking:

        users_data = self.users_storage.load()
        cars_data = self.cars_storage.load()
        bookings_data = self.bookings_storage.load()

        # Проверка пользователя
        user_data = next((u for u in users_data if u["id"] == booking.user_id), None)
        if not user_data:
            raise UserNotFoundError(f"User with id {booking.user_id} not found")

        # Проверка автомобиля
        car_data = next((c for c in cars_data if c["id"] == booking.car_id), None)
        if not car_data:
            raise CarNotFoundError(f"Car with id {booking.car_id} not found")

        # Проверка доступности
        if not car_data["available"]:
            raise CarNotAvailableError(f"Car {booking.car_id} is not available")

        # Расчёт стоимости
        booking.rate_per_hour = car_data["rate_per_hour"]

        # Проверка баланса
        if user_data["balance"] < booking.total_cost:
            raise InsufficientBalanceError("Insufficient balance")

        # Генерация ID брони
        new_id = self.bookings_storage.get_next_id(bookings_data)

        # Создание записи брони
        booking_data = booking.model_dump()
        booking_data["id"] = new_id
        booking_data["rate_per_hour"] = car_data["rate_per_hour"]

        # Обновление баланса пользователя
        user_data["balance"] -= booking.total_cost

        # Обновление статуса автомобиля
        car_data["available"] = False

        # Сохранение изменений (На данном этапе необходимо обеспечить согласованность всех операций сохранения
        # проверить выполнены ли все методы или выбросить исключение)
        self.users_storage.save(users_data)
        self.cars_storage.save(cars_data)
        bookings_data.append(booking_data)
        self.bookings_storage.save(bookings_data)

        logger.info(f"Booking created: {booking_data}, total cost: {booking.total_cost}")
        return Booking(**booking_data)

    # Отмена бронирования, возврат ДС
    def cancel_booking_by_id(self, booking_id: int) -> None:

        bookings_data = self.bookings_storage.load()
        booking_data = next((b for b in bookings_data if b["id"] == booking_id), None)
        if not booking_data:
            raise BookingNotFoundError(f"Booking with id {booking_id} not found")

        # Загрузка пользователей и автомобилей
        users_data = self.users_storage.load()
        cars_data = self.cars_storage.load()

        # Возврат денег пользователю
        user_data = next((u for u in users_data if u["id"] == booking_data["user_id"]), None)
        if user_data:
            refund = booking_data["rate_per_hour"] * booking_data["duration_hours"]
            user_data["balance"] += refund

        # Освобождение автомобиля
        car_data = next((c for c in cars_data if c["id"] == booking_data["car_id"]), None)
        if car_data:
            car_data["available"] = True

        # Удаление брони из списка
        bookings_data = [b for b in bookings_data if b["id"] != booking_id]

        # Сохранение
        # Проверить выполнены ли все методы или выбросить исключение)
        self.users_storage.save(users_data)
        self.cars_storage.save(cars_data)
        self.bookings_storage.save(bookings_data)

        logger.info(f"Booking cancelled: id={booking_id}")
