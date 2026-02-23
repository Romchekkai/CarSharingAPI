from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List
from models.users.User import User
from models.users.UserUpdateModel import UserUpdateModel
from BLL.services.user_service import UserService
from dependencies import get_user_service, verify_api_key
from BLL.exceptions.exceptions import UserNotFoundError, EmailAlreadyExistsError, UserHasActiveBookingsError

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/", response_model=List[User])
async def get_users(name: str | None = Query(None),
                    user_service: UserService = Depends(get_user_service)):
    """
        Получить список всех пользователей.

        Этот эндпоинт возвращает список всех зарегистрированных пользователей.
        При передаче параметра **name** выполняется фильтрация по имени (без учёта регистра).

        - **name** (опционально): строка для поиска по имени.

        ### Пример ответа
        ```json
        [
            {
                "id": 1,
                "name": "Alice",
                "email": "alice@example.com",
                "balance": 100.0
            }
        ]
        ```

        ### Возможные ошибки
        - `401` – неверный API-ключ (если эндпоинт защищён)
        """
    users = user_service.get_users()
    if name:
        name_lower = name.lower()
        users = [u for u in users if name_lower in u.name.lower()]
    return users


@router.get("/{user_id}", response_model=User)
async def get_user(user_id: int,
                   user_service: UserService = Depends(get_user_service)):
    """
        Получить информацию о конкретном пользователе.

        - **user_id**: уникальный идентификатор пользователя.

        ### Возможные ошибки
        - `404` – пользователь не найден
    """
    try:
        return user_service.get_user_by_id(user_id)
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/", response_model=User, status_code=201)
async def create_user(user: User, api_key: str = Depends(verify_api_key),
                      user_service: UserService = Depends(get_user_service)):
    """
        Создать нового пользователя.

        Принимает данные пользователя в теле запроса. Email должен быть уникальным.
        ID генерируется автоматически.

        ### Тело запроса
        - **name**: имя пользователя (минимум 3 символа)
        - **email**: валидный email
        - **balance**: начальный баланс (по умолчанию 0.0)

        ### Пример запроса
        ```json
        {
            "name": "Bob",
            "email": "bob@example.com",
            "balance": 50.0
        }
        ```

        ### Возможные ошибки
        - `400` – email уже занят или данные невалидны
        - `401` – неверный API-ключ
    """
    try:
        return user_service.create_user(user)
    except EmailAlreadyExistsError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{user_id}", response_model=User)
async def update_user(user_id: int, updated: UserUpdateModel,
                      api_key: str = Depends(verify_api_key),
                      user_service: UserService = Depends(get_user_service)):
    """
       Обновить данные пользователя.

       Частичное обновление: можно передать только те поля, которые нужно изменить.
       ID в пути должен соответствовать существующему пользователю.

       ### Пример запроса
       ```json
       {
           "name": "Robert",
           "balance": 200.0
       }
       ```

       ### Возможные ошибки
       - `404` – пользователь не найден
       - `400` – email уже занят другим пользователем
       - `401` – неверный API-ключ
    """
    try:
        existing = user_service.get_user_by_id(user_id)
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # Создаём обновлённый объект, объединяя существующие данные с переданными
    update_data = updated.model_dump(exclude_unset=True)
    new_user_data = existing.model_dump()
    new_user_data.update(update_data)
    new_user = User(**new_user_data)

    try:
        return user_service.update_user_by_id(user_id, new_user)
    except UserNotFoundError as e:
        # Проверка удален ли пользователь
        raise HTTPException(status_code=404, detail=str(e))
    except EmailAlreadyExistsError as e:
        # Конфликт email
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{user_id}", status_code=204)
async def delete_user(user_id: int, api_key: str = Depends(verify_api_key),
                      user_service: UserService = Depends(get_user_service)):
    """
      Удалить пользователя.

      Удаляет пользователя только при отсутствии активных бронирований.

      ### Возможные ошибки
      - `404` – пользователь не найден
      - `409` – у пользователя есть активные бронирования
      - `401` – неверный API-ключ
    """
    try:
        user_service.delete_user_by_id(user_id)
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except UserHasActiveBookingsError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return
