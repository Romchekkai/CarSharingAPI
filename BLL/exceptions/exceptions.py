class UserNotFoundError(Exception):
    pass


class EmailAlreadyExistsError(Exception):
    pass


class UserHasActiveBookingsError(Exception):
    pass


class CarNotFoundError(Exception):
    pass


class CarNotAvailableError(Exception):
    pass


class CarHasActiveBookingsError(Exception):
    pass


class InsufficientBalanceError(Exception):
    pass


class BookingNotFoundError(Exception):
    pass
