from typing import List
from models.users.User import User
from DAL.storage import Storage
from BLL.exceptions.exceptions import UserNotFoundError, EmailAlreadyExistsError, UserHasActiveBookingsError


class UserService:
    def __init__(self, storage: Storage, booking_service=None):
        # :param booking_service: для проверки активных броней
        self.storage = storage
        self.booking_service = booking_service

    def get_users(self) -> List[User]:
        users_data = self.storage.load()
        return [User(**u) for u in users_data]

    def get_user_by_id(self, user_id: int) -> User:
        users_data = self.storage.load()
        user_data = next((u for u in users_data if u["id"] == user_id), None)
        if not user_data:
            raise UserNotFoundError(f"User with id {user_id} not found")
        return User(**user_data)

    def create_user(self, user: User) -> User:
        new_id = None

        def _create(data):
            nonlocal new_id
            # Проверка уникальности email
            if any(u["email"] == user.email for u in data):
                raise EmailAlreadyExistsError(f"Email {user.email} already registered")

            new_id = self.storage.get_next_id(data)
            # сериализация в словарь
            user_data = user.model_dump()
            user_data["id"] = new_id
            data.append(user_data)
            return data

        self.storage.update(_create)
        # После успешного создания возвращаем пользователя с новым ID
        return User(**{**user.model_dump(), "id": new_id})

    def update_user_by_id(self, user_id: int, updated: User) -> User:
        def _update(data):
            for i, u in enumerate(data):
                if u["id"] == user_id:
                    # Проверка уникальности email
                    if updated.email != u["email"]:
                        if any(u2["email"] == updated.email for u2 in data if u2["id"] != user_id):
                            raise EmailAlreadyExistsError(f"Email {updated.email} already used by another user")
                    updated_data = updated.model_dump()
                    updated_data["id"] = user_id
                    data[i] = updated_data
                    return data
            raise UserNotFoundError(f"User with id {user_id} not found")

        self.storage.update(_update)
        return User(**{**updated.model_dump(), "id": user_id})

    def delete_user_by_id(self, user_id: int) -> User:
        # На случай если необходимо временное хранилище удаленных объектов
        deleted_user = self.get_user_by_id(user_id)
        # Проверка активных броней
        if self.booking_service:
            active_bookings = self.booking_service.get_booking_by_user_id(user_id)
            if active_bookings:
                raise UserHasActiveBookingsError(f"User {user_id} has active bookings")

        def _delete(data):
            for i, u in enumerate(data):
                if u["id"] == user_id:
                    del data[i]
                    return data
            raise UserNotFoundError(f"User with id {user_id} not found")

        self.storage.update(_delete)

        return deleted_user
