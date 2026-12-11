"""Real distance sensor emulator adapter."""

from embedded_hil.adapters.real.pico_usb_client import PicoUsbClient


class RealDistanceEmulatorAdapter:
    """Distance sensor emulator backed by a Pico USB CDC client."""

    def __init__(self, client: PicoUsbClient) -> None:
        self._client = client
        self.is_running = False

    def start(self) -> None:
        """Start the emulator and initialize its default state."""
        if self.is_running:
            self._client.set_no_echo()
            return

        self._client.connect()

        try:
            _, protocol_version = self._client.get_version()

            if protocol_version != 1:
                raise RuntimeError(
                    f"Unsupported Pico protocol version: "
                    f"{protocol_version}. Expected 1."
                )

            self._client.set_no_echo()

        except BaseException as start_error:
            try:
                self._client.close()
            except BaseException as cleanup_error:
                raise start_error from cleanup_error
            raise

        self.is_running = True

    def stop(self) -> None:
        """Stop the emulator and release the USB connection."""
        if not self.is_running:
            return

        try:
            try:
                self._client.set_no_echo()
            except BaseException as stop_error:
                try:
                    self._client.close()
                except BaseException as cleanup_error:
                    raise stop_error from cleanup_error
                raise
            else:
                self._client.close()
        finally:
            self.is_running = False

    def reset(self) -> None:
        """Reset the emulator to NO_ECHO without closing the connection."""
        if not self.is_running:
            return

        self._client.set_no_echo()

    def set_distance(self, distance_mm: int) -> None:
        """Set the emulated distance in millimeters."""
        if not self.is_running:
            raise RuntimeError("Emulator is not running")

        if type(distance_mm) is not int:
            raise ValueError("Distance must be an integer in mm")

        if not 20 <= distance_mm <= 4000:
            raise ValueError(
                "Distance must be between 20 and 4000 mm"
            )

        self._client.set_distance(distance_mm)
