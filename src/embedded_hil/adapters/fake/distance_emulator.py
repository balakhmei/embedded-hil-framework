class FakeDistanceEmulatorAdapter:
    """In-memory distance emulator with Pico-compatible behavior."""

    def __init__(self) -> None:
        self.distance_mm: int | None = None
        self.is_running = False

    def start(self) -> None:
        self.distance_mm = None
        self.is_running = True

    def stop(self) -> None:
        self.distance_mm = None
        self.is_running = False

    def reset(self) -> None:
        self.distance_mm = None

    def set_distance(self, distance_mm: int) -> None:
        if not self.is_running:
            raise RuntimeError("Emulator is not running")

        if type(distance_mm) is not int:
            raise ValueError("Distance must be an integer in mm")

        if not 20 <= distance_mm <= 4000:
            raise ValueError("Distance must be between 20 and 4000 mm")

        self.distance_mm = distance_mm
