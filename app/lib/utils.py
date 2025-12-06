import time


class TimeoutTimer:
    """
    A timer class that allows checking if a timeout has occurred.

    Attributes:
        _due (bool): Flag indicating if the timeout has occurred.
        _last_time (float): The last recorded time.
        _delay_sec (float): The delay in seconds for the timeout.

    Methods:
        is_timeout() -> bool: Checks if the timeout has occurred.
        start(delay_sec: float) -> None: Starts the timer with the specified delay.

    Examples:
        timer = TimeoutTimer()
        timer.start(5.0)
        while not timer.is_timeout:
            # Do something
            pass
    """

    def __init__(self) -> None:
        self._due = False
        self._last_time = 0.0
        self._delay_sec = 0.0

    @property
    def is_timeout(self) -> bool:
        """
        Checks if the timeout has occurred.

        Returns:
            bool: True if the timeout has occurred, False otherwise.
        """
        current_time = time.monotonic()
        if current_time - self._last_time >= self._delay_sec:
            self._due = True
        elif current_time < self._last_time:
            self._last_time = time.monotonic()
        return self._due

    def start(self, delay_sec: float) -> None:
        """
        Starts the timer with the specified delay.

        Args:
            delay_sec (float): The delay in seconds for the timeout.
        """
        self._due = False
        self._last_time = time.monotonic()
        self._delay_sec = delay_sec


class ExecutionTimer:
    """
    A timer class that measures the execution time of a block of code.

    Attributes:
        _start_time (float): The start time of the timer.

    Methods:
        execution_time() -> float: Get the execution time in seconds.
        start() -> None: Start the timer.

    Examples:
        timer = ExecutionTimer()
        timer.start()
        # Code block to measure
        print(f"Execution time: {timer.execution_time} seconds")
    """
    def __init__(self) -> None:
        self._start_time = 0.0

    @property
    def execution_time(self) -> float:
        """
        Get the execution time in seconds.

        Returns:
            float: The execution time in seconds.
        """
        execution_time = time.monotonic() - self._start_time
        if execution_time < 0:
            return 0
        return execution_time

    def start(self) -> None:
        """
        Start the timer.
        """
        self._start_time = time.monotonic()


class Signal:
    """
    A class representing a signal that can be connected to and emitted.

    Attributes:
        subscribers (list): A list of callback functions subscribed to the signal.

    Methods:
        connect(callback): Connects a callback function to the signal.
        emit(*args, **kwargs): Emits the signal, calling all subscribed callback functions with the provided arguments.

    Examples:
        def callback_function(arg1, arg2):
            print(f"Callback function called with arguments: {arg1}, {arg2}")

        signal = Signal()
        signal.connect(callback_function)
        signal.emit("Hello", "World")
    """

    def __init__(self):
        self.subscribers = []

    def connect(self, callback):
        """
        Connects a callback function to the signal.

        Args:
            callback (function): The callback function to be connected to the signal.
        """
        self.subscribers.append(callback)

    def emit(self, *args, **kwargs):
        """
        Emits the signal, calling all subscribed callback functions with the provided arguments.

        Args:
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.
        """
        for subscriber in self.subscribers:
            subscriber(*args, **kwargs)
