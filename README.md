# Car Sharing API

REST API для сервиса каршеринга, реализованное на FastAPI с хранением данных в JSON-файлах. Проект демонстрирует использование современного стека: FastAPI, Pydantic, pytest, а также принципы построения чистой архитектуры с разделением на слои (модели, сервисы, роутеры, хранилище).

## Возможности

- Управление пользователями (CRUD)
- Управление автомобилями (CRUD)
- Бронирование автомобилей с проверкой баланса и доступности
- Автоматический расчёт стоимости бронирования
- Отмена бронирования с возвратом средств
- Фильтрация списков по query-параметрам
- Защита операций изменения API-ключом
- Потокобезопасное хранение данных в JSON (threading.Lock)

## Технологии

- Python 3.10+
- FastAPI
- Pydantic (с валидацией email)
- Uvicorn
- Pytest
- JSON (файловое хранилище)

## Установка

1. Клонируйте репозиторий:
   ```bash
   git clone https://github.com/yourusername/CarSharingAPI.git
   cd CarSharingAPI
   
2. Создайте и активируйте виртуальное окружение (рекомендуется):
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate     # Windows
   
3. Установите зависимости:
   ```bash
   pip install -r requirements.txt
## Запуск сервера
    uvicorn main:app --reload
## Документация API
    http://127.0.0.1:8000/docs
## Тестирование
    pytest tests/ -v
