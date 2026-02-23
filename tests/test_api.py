import pytest
from fastapi.testclient import TestClient
import json
from datetime import datetime
from main import app
from dependencies import get_user_service, get_car_service, get_booking_service
from DAL.storage import Storage
from BLL.services.user_service import UserService
from BLL.services.car_service import CarService
from BLL.services.booking_service import BookingService

# Ключ API для защищённых эндпоинтов (POST, PUT, DELETE)
API_KEY = "secret123"


@pytest.fixture
def override_dependencies(tmp_path):
    # Создаём временные хранилища
    user_storage = Storage(str(tmp_path / "test_users.json"))
    car_storage = Storage(str(tmp_path / "test_cars.json"))
    booking_storage = Storage(str(tmp_path / "test_bookings.json"))

    booking_svc = BookingService(booking_storage, user_storage, car_storage)
    user_svc = UserService(user_storage, booking_svc)
    car_svc = CarService(car_storage, booking_svc)

    from dependencies import get_user_service, get_car_service, get_booking_service
    app.dependency_overrides[get_user_service] = lambda: user_svc
    app.dependency_overrides[get_car_service] = lambda: car_svc
    app.dependency_overrides[get_booking_service] = lambda: booking_svc

    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client(override_dependencies):
    with TestClient(app) as c:
        yield c


# ------------------------------------------------------------
# Тест 1: создать пользователя → получить по id
# ------------------------------------------------------------
def test_create_user_and_get_by_id(client):
    # Создаём первого пользователя
    resp1 = client.post("/users", json={"name": "Alice", "email": "alice@ex.com", "balance": 100},
                        headers={"X-API-Key": API_KEY})
    assert resp1.status_code == 201
    id1 = resp1.json()["id"]

    # Создаём второго пользователя
    resp2 = client.post("/users", json={"name": "Bob", "email": "bob@ex.com", "balance": 50},
                        headers={"X-API-Key": API_KEY})
    assert resp2.status_code == 201
    id2 = resp2.json()["id"]

    # Проверяем, что ID второго на 1 больше первого
    assert id2 == id1 + 1

    # Проверяем, что можно получить первого по ID
    resp = client.get(f"/users/{id1}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Alice"


# ------------------------------------------------------------
# Тест 2: успешное бронирование + проверка списания денег и available=False
# ------------------------------------------------------------
def test_successful_booking(client):
    # 1. Создаём пользователя с балансом 200
    user_resp = client.post("/users", json={
        "name": "Анна",
        "email": "anna@example.com",
        "balance": 200.0
    }, headers={"X-API-Key": API_KEY})
    assert user_resp.status_code == 201
    user_id = user_resp.json()["id"]

    # 2. Создаём машину со стоимостью 15.5 в час
    car_resp = client.post("/cars", json={
        "model": "Toyota Camry",
        "location": "Москва",
        "rate_per_hour": 15.5,
        "available": True
    }, headers={"X-API-Key": API_KEY})
    assert car_resp.status_code == 201
    car_id = car_resp.json()["id"]

    # 3. Бронируем машину на 2 часа
    booking_data = {
        "user_id": user_id,
        "car_id": car_id,
        "start_time": datetime.now().isoformat(),
        "duration_hours": 2
    }
    booking_resp = client.post("/bookings", json=booking_data, headers={"X-API-Key": API_KEY})
    assert booking_resp.status_code == 201, f"Ошибка бронирования: {booking_resp.text}"

    # 4. Проверяем данные брони
    booking = booking_resp.json()
    assert booking["user_id"] == user_id
    assert booking["car_id"] == car_id
    assert booking["duration_hours"] == 2
    assert booking["rate_per_hour"] == 15.5
    # total_cost должно быть 15.5 * 2 = 31.0
    assert booking["total_cost"] == 31.0

    # 5. Проверяем, что у пользователя списались деньги
    user_resp = client.get(f"/users/{user_id}")
    user = user_resp.json()
    assert user["balance"] == 200.0 - 31.0  # должно стать 169.0

    # 6. Проверяем, что машина стала недоступна
    car_resp = client.get(f"/cars/{car_id}")
    car = car_resp.json()
    assert car["available"] is False


# ------------------------------------------------------------
# Тест 3: попытка бронирования без денег / занятой машины → ошибка
# ------------------------------------------------------------
def test_booking_errors(client):
    # === Часть 1: Недостаточно денег ===
    # Создаём пользователя с балансом 10 (мало)
    poor_user_resp = client.post("/users", json={
        "name": "Бедный",
        "email": "poor@example.com",
        "balance": 10.0
    }, headers={"X-API-Key": API_KEY})
    assert poor_user_resp.status_code == 201
    poor_user_id = poor_user_resp.json()["id"]

    # Создаём машину с ценой 20 в час
    car_resp = client.post("/cars", json={
        "model": "BMW",
        "location": "Москва",
        "rate_per_hour": 20.0
    }, headers={"X-API-Key": API_KEY})
    assert car_resp.status_code == 201
    car_id = car_resp.json()["id"]

    # Пытаемся забронировать на 1 час (стоимость 20, у пользователя 10)
    booking_data = {
        "user_id": poor_user_id,
        "car_id": car_id,
        "start_time": datetime.now().isoformat(),
        "duration_hours": 1
    }
    resp = client.post("/bookings", json=booking_data, headers={"X-API-Key": API_KEY})
    # Ожидаем ошибку 400 (Bad Request) с сообщением о недостатке средств
    assert resp.status_code == 400
    assert "Insufficient balance" in resp.text

    # === Часть 2: Машина уже занята ===
    # Создаём другого пользователя с деньгами
    rich_user_resp = client.post("/users", json={
        "name": "Богатый",
        "email": "rich@example.com",
        "balance": 100.0
    }, headers={"X-API-Key": API_KEY})
    assert rich_user_resp.status_code == 201
    rich_user_id = rich_user_resp.json()["id"]

    # Бронируем ту же машину успешно
    booking_data2 = {
        "user_id": rich_user_id,
        "car_id": car_id,
        "start_time": datetime.now().isoformat(),
        "duration_hours": 1
    }
    resp = client.post("/bookings", json=booking_data2, headers={"X-API-Key": API_KEY})
    assert resp.status_code == 201

    # Теперь пытаемся забронировать эту же машину снова (тем же или другим пользователем)
    resp = client.post("/bookings", json=booking_data2, headers={"X-API-Key": API_KEY})
    # Ожидаем ошибку 409 (Conflict) с сообщением, что машина недоступна
    assert resp.status_code == 409
    assert "not available" in resp.text


# ------------------------------------------------------------
# Тест 4: фильтрация по query-параметрам
# ------------------------------------------------------------
def test_query_filtering(client):
    # Перед созданием проверим, что хранилище пусто
    resp = client.get("/users")
    print("Пользователи до создания:", resp.json())
    assert resp.json() == [], "Хранилище не пусто в начале теста!"

    # Создаём пользователей
    users = [
        {"name": "Alice", "email": "alice@ex.com", "balance": 100},
        {"name": "Bob", "email": "bob@ex.com", "balance": 200},
        {"name": "Alex", "email": "alex@ex.com", "balance": 300}
    ]
    for u in users:
        client.post("/users", json=u, headers={"X-API-Key": "secret123"})

    # Проверим, что теперь их ровно 3
    resp = client.get("/users")
    print("Все пользователи после создания:", [u["name"] for u in resp.json()])
    assert len(resp.json()) == 3

    # Фильтрация
    resp = client.get("/users?name=al")
    data = resp.json()
    print("Пользователи с 'al':", [u["name"] for u in data])
    assert len(data) == 2
    names = {u["name"] for u in data}
    assert names == {"Alice", "Alex"}


# ------------------------------------------------------------
# Тест 5: проверка сохранения данных в JSON после операций
# ------------------------------------------------------------
def test_data_persistence(client, tmp_path):
    # Выполняем операции (убедимся, что они успешны)
    resp = client.post("/users", json={"name": "Eve", "email": "eve@ex.com", "balance": 150.0},
                       headers={"X-API-Key": "secret123"})
    assert resp.status_code == 201, f"Ошибка создания пользователя: {resp.text}"

    resp = client.post("/cars", json={"model": "Ford", "location": "Village", "rate_per_hour": 12.0},
                       headers={"X-API-Key": "secret123"})
    assert resp.status_code == 201, f"Ошибка создания машины: {resp.text}"

    booking_data = {
        "user_id": 1,
        "car_id": 1,
        "start_time": datetime.now().isoformat(),
        "duration_hours": 3
    }
    resp = client.post("/bookings", json=booking_data, headers={"X-API-Key": "secret123"})
    assert resp.status_code == 201, f"Ошибка создания брони: {resp.text}"

    # Проверяем файлы прямо в tmp_path (как и было указано при создании хранилищ)
    users_file = tmp_path / "test_users.json"
    cars_file = tmp_path / "test_cars.json"
    bookings_file = tmp_path / "test_bookings.json"

    assert users_file.exists(), f"Файл {users_file} не существует"
    assert cars_file.exists(), f"Файл {cars_file} не существует"
    assert bookings_file.exists(), f"Файл {bookings_file} не существует"

    # Дополнительно можно проверить содержимое
    with open(users_file) as f:
        users = json.load(f)
    assert len(users) == 1
    assert users[0]["balance"] == 150.0 - 36.0  # после брони
