class CustomBaseException(Exception):
    """Base class for all custom exceptions."""

    def __init__(self, code, message):
        self.code = code
        self.message = message
        super().__init__(f"[Exception {code}] {message}")


class CustomError(CustomBaseException):
    """Base class for errors."""
    pass


class StationNameError(CustomError):
    """Base class for station name related errors."""
    pass


class StationNameTypeError(StationNameError):
    def __init__(self, message="Station name must be a string"):
        super().__init__(3001, message)


class StationNameLengthError(StationNameError):
    def __init__(self, message="Station name must be between 5 and 9 characters"):
        super().__init__(3002, message)


class StationNameFormatError(StationNameError):
    def __init__(self, message="Station name is not in the correct format"):
        super().__init__(3003, message)


class ShuttleIdError(CustomError):
    """Base class for shuttle ID related errors."""
    pass


class ShuttleIdTypeError(ShuttleIdError):
    def __init__(self, message="Shuttle ID must be a number string"):
        super().__init__(4001, message)


class ShuttleIdRangeError(ShuttleIdError):
    def __init__(self, message="Shuttle ID must be between 1 and 999"):
        super().__init__(4002, message)


class IPAddressError(CustomError):
    """Base class for IP address related errors."""
    pass


class IPAddressSectionError(IPAddressError):
    def __init__(self, message="IP address must have 4 sections"):
        super().__init__(5001, message)


class IPAddressTypeError(IPAddressError):
    def __init__(self, message="IP address must be a number string"):
        super().__init__(5002, message)


class IPAddressRangeError(IPAddressError):
    def __init__(self, message="IP address must be between 0 and 255"):
        super().__init__(5003, message)


class PacketError(CustomError):
    """Base class for packet related errors."""
    pass


class PacketLengthError(PacketError):
    def __init__(self, message="Received packet message length is 0"):
        super().__init__(6001, message)
