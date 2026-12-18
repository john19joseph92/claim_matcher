class ApplicationException(Exception):
    pass


class AddressNotFoundException(
    ApplicationException
):
    pass


class InvalidRequestException(
    ApplicationException
):
    pass


class DatabaseException(
    ApplicationException
):
    pass
