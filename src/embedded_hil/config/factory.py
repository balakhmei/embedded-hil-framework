from typing import Any

from embedded_hil.adapters.real.serial import RealSerialAdapter
from embedded_hil.adapters.real.relay import RealRelayAdapter
from embedded_hil.adapters.real.camera import RealCameraAdapter
from embedded_hil.adapters.real.distance_emulator import RealDistanceEmulatorAdapter
from embedded_hil.adapters.real.pico_usb_client import PicoUsbClient
from embedded_hil.config.validation import validate_distance_emulator_config
from embedded_hil.discovery import serial as serial_discovery


def create_uart_adapter(config: dict[str, Any]) -> RealSerialAdapter:
    driver = config.get("driver")

    if driver == "pyserial":
        port = config["port"]

        if port == "auto":
            if "vid" not in config or "pid" not in config:
                raise ValueError(
                    "UART auto discovery requires VID and PID"
                )

            vid = config["vid"]
            pid = config["pid"]
            
            for usb_id in (vid, pid):
                if (
                    type(usb_id) is not int
                    or not 0 <= usb_id <= 0xFFFF
                ):
                    raise ValueError(
                        "UART VID and PID must be 16-bit integers"
                    )

            discovery_kwargs = {
                "vid": vid,
                "pid": pid,
            }

            if "serial_number" in config:
                serial_number = config["serial_number"]

                if (
                    not isinstance(serial_number, str)
                    or not serial_number.strip()
                ):
                    raise ValueError(
                        "UART serial_number must be a non-empty string"
                    )

                discovery_kwargs["serial_number"] = serial_number

            port = serial_discovery.find_serial_port(
                **discovery_kwargs,
            )

            if port is None:
                raise ValueError(
                    "UART device not found for configured VID/PID"
                )

        return RealSerialAdapter(
            port=port,
            baudrate=config["baudrate"],
            timeout=config.get("timeout", 1.0),
        )

    raise ValueError(f"Unsupported UART driver: {driver}")


def create_relay_adapter(config: dict[str, Any]) -> RealRelayAdapter:
    """Create a relay adapter from hardware configuration."""
    driver = config.get("driver")

    if driver == "usb_relay":
        port = config.get("port")

        if port is None:
            raise ValueError("Relay port is required")

        if not isinstance(port, str) or not port.strip():
            raise ValueError(
                "Relay port must be a non-empty string"
            )

        if port == "auto":
            if "vid" not in config or "pid" not in config:
                raise ValueError(
                    "Relay auto discovery requires VID and PID"
                )

            vid = config["vid"]
            pid = config["pid"]

            for usb_id in (vid, pid):
                if type(usb_id) is not int or not 0 <= usb_id <= 0xFFFF:
                    raise ValueError(
                        "Relay VID and PID must be 16-bit integers"
                    )

            port = serial_discovery.find_serial_port(
                vid=vid,
                pid=pid,
            )

            if port is None:
                raise ValueError(
                    "Relay device not found for configured VID/PID"
                )

        channels = config.get("channels")

        if type(channels) is not int or channels != 4:
            raise ValueError(
                "LCUS-4 relay requires exactly 4 channels"
            )

        return RealRelayAdapter(port=port)

    raise ValueError(f"Unsupported relay driver: {driver}")


def create_camera_adapter(
    config: dict[str, Any],
) -> RealCameraAdapter:
    """Create a camera adapter without opening the device."""
    driver = config.get("driver")

    if driver != "picamera2":
        raise ValueError(
            f"Unsupported camera driver: {driver}"
        )

    width = config.get("width", 640)
    height = config.get("height", 480)
    camera_index = config.get("camera_index", 0)
    autofocus = config.get("autofocus", False)

    if (
        type(width) is not int
        or width <= 0
        or type(height) is not int
        or height <= 0
    ):
        raise ValueError(
            "Camera width and height must be positive integers"
        )

    if type(camera_index) is not int or camera_index < 0:
        raise ValueError(
            "Camera index must be a non-negative integer"
        )

    if type(autofocus) is not bool:
        raise ValueError(
            "Camera autofocus must be a boolean"
        )

    return RealCameraAdapter(
        width=width,
        height=height,
        camera_index=camera_index,
        autofocus=autofocus,
    )


def create_distance_emulator_adapter(
    config: dict[str, Any],
) -> RealDistanceEmulatorAdapter:
    """Create a distance emulator adapter without opening the device."""
    validate_distance_emulator_config(config)

    port = config["port"]

    if port == "auto":
        port = serial_discovery.find_serial_port(
            vid=config["vid"],
            pid=config["pid"],
            serial_number=config.get("serial_number"),
        )

        if port is None:
            raise ValueError(
                "Distance emulator device not found for configured VID/PID"
            )

    client = PicoUsbClient(
        port=port,
        baudrate=config.get("baudrate", 115200),
        timeout=config.get("timeout", 3.0),
    )

    return RealDistanceEmulatorAdapter(client=client)


def create_hardware_adapters(
    config: dict[str, Any],
) -> dict[
    str,
    RealSerialAdapter
    | RealRelayAdapter
    | RealCameraAdapter
    | RealDistanceEmulatorAdapter,
]:
    """Create hardware adapters without opening connections."""
    adapters: dict[
        str,
        RealSerialAdapter
        | RealRelayAdapter
        | RealCameraAdapter
        | RealDistanceEmulatorAdapter,
    ] = {
        "uart": create_uart_adapter(config["uart"]),
        "relay": create_relay_adapter(config["relay"]),
    }

    if "camera" in config:
        adapters["camera"] = create_camera_adapter(config["camera"])

    if "distance_emulator" in config:
        adapters["distance_emulator"] = create_distance_emulator_adapter(
            config["distance_emulator"]
        )

    return adapters
