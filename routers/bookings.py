from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List
from models.users.Booking import Booking
from BLL.services.booking_service import BookingService
from dependencies import get_booking_service, verify_api_key
from BLL.exceptions.exceptions import (
    UserNotFoundError, CarNotFoundError, CarNotAvailableError,
    InsufficientBalanceError, BookingNotFoundError
)

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("/", response_model=List[Booking])
async def get_bookings(user_id: int | None = Query(None,
                                                   description="Получить список актив. бронир."),
                       booking_service: BookingService = Depends(get_booking_service)):
    return booking_service.get_bookings(user_id)


@router.get("/{booking_id}", response_model=Booking)
async def get_booking(booking_id: int,
                      booking_service: BookingService = Depends(get_booking_service)):
    """
        Получить бронирование по id.
    """
    try:
        return booking_service.get_booking_by_id(booking_id)
    except BookingNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/", response_model=Booking, status_code=201)
async def create_booking(booking: Booking,
                         api_key: str = Depends(verify_api_key),
                         booking_service: BookingService = Depends(get_booking_service)):
    """
            Создать новое бронирование.
            ## Проверка доступности автомобиля и баланса пользователя
    """
    try:
        return booking_service.create_booking(booking)
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except CarNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except CarNotAvailableError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except InsufficientBalanceError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{booking_id}", status_code=204)
async def cancel_booking(booking_id: int,
                         api_key: str = Depends(verify_api_key),
                         booking_service: BookingService = Depends(get_booking_service)):
    """
            Отмена бронирования по id. и возврат денежных средств
    """
    try:
        booking_service.cancel_booking_by_id(booking_id)
    except BookingNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return
