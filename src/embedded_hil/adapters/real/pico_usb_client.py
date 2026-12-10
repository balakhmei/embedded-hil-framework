"""USB CDC client for Pico HC-SR04 Emulator Protocol v1."""

import time

import serial


class PicoUsbClient:
    """Communicate with the Pico emulator over USB CDC."""

    def __init__(
        self,
        port: str,
        baudrate: int = 115200,
        timeout: float = 3.0,
    ) -> None:
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self._serial: serial.Serial | None = None
        self._next_request_id = 1

    def connect(self) -> None:
        """Open the USB CDC connection."""
        if self._serial is not None:
            raise RuntimeError("Pico USB connection is already open")

        self._serial = serial.Serial(
            port=self.port,
            baudrate=self.baudrate,
            timeout=self.timeout,
            write_timeout=self.timeout,
        )

    def close(self) -> None:
        """Close the USB CDC connection."""
        if self._serial is None:
            return

        try:
            self._serial.close()
        finally:
            self._serial = None

    def get_version(self) -> tuple[str, int]:
        """Request emulator firmware and protocol versions."""
        if self._serial is None:
            raise RuntimeError("Pico USB connection is not open")

        request_id = self._next_request_id

        if request_id > 65535:
            raise RuntimeError("Pico request ID limit reached")

        self._next_request_id += 1

        command = f"{request_id} VERSION\n".encode("ascii")

        written = self._serial.write(command)

        if written != len(command):
            raise serial.SerialTimeoutException(
                "Incomplete Pico USB command write"
            )

        deadline = time.monotonic() + self.timeout

        while True:
            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise TimeoutError("Pico VERSION response timeout")

            self._serial.timeout = remaining
            response = self._serial.readline()

            if not response:
                raise TimeoutError("Pico VERSION response timeout")

            parts = response.decode("ascii").strip().split()

            if not parts:
                raise ValueError("Invalid Pico VERSION response")

            if parts[0].isdigit() and int(parts[0]) < request_id:
                continue

            if (
                len(parts) != 6
                or parts[0] != str(request_id)
                or parts[1] != "OK"
                or parts[2] != "VERSION"
                or parts[4] != "PROTOCOL"
            ):
                raise ValueError("Invalid Pico VERSION response")

            return parts[3], int(parts[5])

    def get_config(self) -> tuple[str, int | None]:
        if self._serial is None:
            raise RuntimeError("Pico USB connection is not open")

        request_id = self._next_request_id
        if request_id > 65535:
            raise RuntimeError("Pico request ID limit reached")

        self._next_request_id += 1

        command = f"{request_id} GET\n".encode("ascii")
        written = self._serial.write(command)

        if written != len(command):
            raise serial.SerialTimeoutException(
                "Incomplete Pico USB command write"
            )

        deadline = time.monotonic() + self.timeout

        while True:
            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise TimeoutError("Pico GET response timeout")

            self._serial.timeout = remaining
            response = self._serial.readline()

            if not response:
                raise TimeoutError("Pico GET response timeout")

            parts = response.decode("ascii").strip().split()

            if not parts:
                raise ValueError("Invalid Pico GET response")

            if parts[0].isdigit() and int(parts[0]) < request_id:
                continue

            if (
                len(parts) == 4
                and parts[0] == str(request_id)
                and parts[1:4] == ["OK", "GET", "NO_ECHO"]
            ):
                return "NO_ECHO", None

            if (
                len(parts) == 5
                and parts[0] == str(request_id)
                and parts[1:4] == ["OK", "GET", "DISTANCE"]
            ):
                try:
                    distance_mm = int(parts[4])
                except ValueError as exc:
                    raise ValueError(
                        "Invalid Pico GET distance"
                    ) from exc

                if not 20 <= distance_mm <= 4000:
                    raise ValueError(
                        "Pico GET distance out of range"
                    )

                return "DISTANCE", distance_mm

            raise ValueError("Invalid Pico GET response")

    def set_distance(self, distance_mm: int) -> None:
        if self._serial is None:
            raise RuntimeError("Pico USB connection is not open")

        if (
            isinstance(distance_mm, bool)
            or not isinstance(distance_mm, int)
            or not 20 <= distance_mm <= 4000
        ):
            raise ValueError("Pico distance must be 20..4000 mm")

        request_id = self._next_request_id
        if request_id > 65535:
            raise RuntimeError("Pico request ID limit reached")

        self._next_request_id += 1

        command = f"{request_id} DISTANCE {distance_mm}\n".encode("ascii")
        written = self._serial.write(command)

        if written != len(command):
            raise serial.SerialTimeoutException(
                "Incomplete Pico USB command write"
            )

        deadline = time.monotonic() + self.timeout

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Pico DISTANCE response timeout")

            self._serial.timeout = remaining
            response = self._serial.readline()

            if not response:
                raise TimeoutError("Pico DISTANCE response timeout")

            parts = response.decode("ascii").strip().split()

            if not parts:
                raise ValueError("Invalid Pico DISTANCE response")

            if parts[0].isdigit() and int(parts[0]) < request_id:
                continue

            if parts != [
                str(request_id),
                "OK",
                "DISTANCE",
                str(distance_mm),
            ]:
                raise ValueError("Invalid Pico DISTANCE response")

            return

    def set_no_echo(self) -> None:
        if self._serial is None:
            raise RuntimeError("Pico USB connection is not open")

        request_id = self._next_request_id
        if request_id > 65535:
            raise RuntimeError("Pico request ID limit reached")

        self._next_request_id += 1

        command = f"{request_id} NO_ECHO\n".encode("ascii")
        written = self._serial.write(command)

        if written != len(command):
            raise serial.SerialTimeoutException(
                "Incomplete Pico USB command write"
            )

        deadline = time.monotonic() + self.timeout

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Pico NO_ECHO response timeout")

            self._serial.timeout = remaining
            response = self._serial.readline()

            if not response:
                raise TimeoutError("Pico NO_ECHO response timeout")

            parts = response.decode("ascii").strip().split()

            if not parts:
                raise ValueError("Invalid Pico NO_ECHO response")

            if parts[0].isdigit() and int(parts[0]) < request_id:
                continue

            if parts != [str(request_id), "OK", "NO_ECHO"]:
                raise ValueError("Invalid Pico NO_ECHO response")

            return
