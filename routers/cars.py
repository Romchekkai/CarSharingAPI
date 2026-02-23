from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List
from models.cars.Car import Car
from BLL.services.car_service import CarService
from models.cars.CarUpdateModel import CarUpdateModel
from dependencies import get_car_service, verify_api_key
from BLL.exceptions.exceptions import CarNotFoundError, CarHasActiveBookingsError

router = APIRouter(prefix="/cars", tags=["cars"])


@router.get("/", response_model=List[Car])
async def get_cars(available: bool | None = Query(None),
                   car_service: CarService = Depends(get_car_service)):
    """
        Получить список автомобилей
        ## param: available - получить список свободных для бронирования авто.
    """
    return car_service.get_cars(available)


@router.get("/{car_id}", response_model=Car)
async def get_car(car_id: int,
                  car_service: CarService = Depends(get_car_service)):
    """
         Получить автомобиль по id
    """
    try:
        return car_service.get_car_by_id(car_id)
    except CarNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/", response_model=Car, status_code=201)
async def create_car(car: Car,
                     api_key: str = Depends(verify_api_key),
                     car_service: CarService = Depends(get_car_service)):
    """
             Создать автомобиль (добавить в хранилище)
    """
    return car_service.create_car(car)


@router.put("/{car_id}", response_model=Car)
async def update_car(car_id: int, updated: CarUpdateModel,
                     api_key: str = Depends(verify_api_key),
                     car_service: CarService = Depends(get_car_service)):
    """
             Обновление автомобиля по id
             ## Передача новых данных в теле запроса
    """
    try:
        existing = car_service.get_car_by_id(car_id)
    except CarNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

    update_data = updated.model_dump(exclude_unset=True)
    new_car_data = existing.model_dump()
    new_car_data.update(update_data)
    new_car = Car(**new_car_data)

    return car_service.update_car_by_id(car_id, new_car)


@router.delete("/{car_id}", status_code=204)
async def delete_car(car_id: int,
                     api_key: str = Depends(verify_api_key),
                     car_service: CarService = Depends(get_car_service)):
    """
             Удалить автомобиль по id
    """
    try:
        car_service.delete_car_by_id(car_id)
    except CarNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except CarHasActiveBookingsError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return
