import math

from typing import Any

from embedded_hil.adapters.real import relay


def validate_bench_config(config: dict[str, Any]) -> None:
    if "hardware" not in config:
        raise ValueError(
            "Missing hardware configuration"
        )

    hardware = config["hardware"]
    
    if not isinstance(hardware, dict):
        raise ValueError(
            "hardware must be a mapping"
        )

    if "uart" not in hardware:
        raise ValueError(
            "Missing hardware configuration: uart"
        )

    uart = hardware["uart"]
    
    if not isinstance(uart, dict):
        raise ValueError(
            "uart must be a mapping"
        )

    if "driver" not in uart:
        raise ValueError(
            "Missing UART configuration: driver"
        )

    uart_driver = uart["driver"]

    if uart_driver != "pyserial":
        raise ValueError(
            f"Invalid UART driver: {uart_driver}"
        )

    if "port" not in uart:
        raise ValueError(
            "Missing UART configuration: port"
        )

    port = uart["port"]

    if not isinstance(port, str) or not port.strip():
        raise ValueError(
            f"Invalid UART port: {port}"
        )

    if "baudrate" not in uart:
        raise ValueError(
            "Missing UART configuration: baudrate"
        )

    baudrate = uart["baudrate"]

    if type(baudrate) is not int or baudrate <= 0:
        raise ValueError(
            f"Invalid UART baudrate: {baudrate}"
        )

    if "relay" not in hardware:
        raise ValueError(
            "Missing hardware configuration: relay"
        )

    relay = hardware["relay"]
    
    if not isinstance(relay, dict):
        raise ValueError(
            "relay must be a mapping"
        )

    if "driver" not in relay:
        raise ValueError(
            "Missing relay configuration: driver"
        )

    relay_driver = relay["driver"]

    if relay_driver != "usb_relay":
        raise ValueError(
            f"Invalid relay driver: {relay_driver}"
        )

    if "channels" not in relay:
        raise ValueError(
            "Missing relay configuration: channels"
        )

    channels = relay["channels"]

    if type(channels) is not int or channels <= 0:
        raise ValueError(
            f"Invalid relay channels: {channels}"
        )

    if "camera" in hardware:
        camera = hardware["camera"]

        if not isinstance(camera, dict):
            raise ValueError(
                "camera must be a mapping"
            )

        driver = camera.get("driver")

        if driver != "picamera2":
            raise ValueError(
                f"Invalid camera driver: {driver}"
            )

        width = camera.get("width", 640)
        height = camera.get("height", 480)
        camera_index = camera.get("camera_index", 0)

        if (
            type(width) is not int
            or width <= 0
            or type(height) is not int
            or height <= 0
        ):
            raise ValueError(
                "Camera width and height must be positive integers"
            )

        if (
            type(camera_index) is not int
            or camera_index < 0
        ):
            raise ValueError(
                "Camera index must be a non-negative integer"
            )

        autofocus = camera.get("autofocus", False)

        if type(autofocus) is not bool:
            raise ValueError(
                "Camera autofocus must be a boolean"
            )

    if "distance_emulator" in hardware:
        validate_distance_emulator_config(
            hardware["distance_emulator"]
        )


def validate_distance_emulator_config(config: object) -> None:
    """Validate distance emulator hardware configuration."""
    if not isinstance(config, dict):
        raise ValueError(
            "distance_emulator must be a mapping"
        )

    if "driver" not in config:
        raise ValueError(
            "Missing distance emulator configuration: driver"
        )

    driver = config["driver"]

    if driver != "pico_hcsr04":
        raise ValueError(
            f"Invalid distance emulator driver: {driver}"
        )

    if "port" not in config:
        raise ValueError(
            "Missing distance emulator configuration: port"
        )

    port = config["port"]

    if not isinstance(port, str) or not port.strip():
        raise ValueError(
            f"Invalid distance emulator port: {port}"
        )

    baudrate = config.get("baudrate", 115200)

    if type(baudrate) is not int or baudrate <= 0:
        raise ValueError(
            f"Invalid distance emulator baudrate: {baudrate}"
        )

    timeout = config.get("timeout", 3.0)

    if type(timeout) not in (int, float) or timeout <= 0:
        raise ValueError(
            "Invalid distance emulator timeout"
        )

    try:
        finite_timeout = math.isfinite(timeout)
    except OverflowError as error:
        raise ValueError(
            "Invalid distance emulator timeout"
        ) from error

    if not finite_timeout:
        raise ValueError(
            "Invalid distance emulator timeout"
        )

    if port == "auto":
        if "vid" not in config or "pid" not in config:
            raise ValueError(
                "Distance emulator auto discovery requires VID and PID"
            )

        vid = config["vid"]
        pid = config["pid"]

        for usb_id in (vid, pid):
            if (
                type(usb_id) is not int
                or not 0 <= usb_id <= 0xFFFF
            ):
                raise ValueError(
                    "Distance emulator VID and PID must be 16-bit integers"
                )

        if "serial_number" in config:
            serial_number = config["serial_number"]

            if (
                not isinstance(serial_number, str)
                or not serial_number.strip()
            ):
                raise ValueError(
                    "Distance emulator serial_number must be a non-empty string"
                )
