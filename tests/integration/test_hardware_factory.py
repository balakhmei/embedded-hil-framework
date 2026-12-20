import pytest

from pathlib import Path

from unittest.mock import patch

from embedded_hil.adapters.real.serial import RealSerialAdapter
from embedded_hil.adapters.real.relay import RealRelayAdapter
from embedded_hil.adapters.real.camera import RealCameraAdapter
from embedded_hil.adapters.real.distance_emulator import (
    RealDistanceEmulatorAdapter,
)
from embedded_hil.config.factory import create_uart_adapter
from embedded_hil.config.factory import create_relay_adapter
from embedded_hil.config.factory import create_hardware_adapters
from embedded_hil.config.loader import load_yaml_config
from embedded_hil.config.validation import validate_bench_config
from embedded_hil.core.hil_session import HILSession


def test_create_uart_adapter_from_yaml() -> None:
    config_path = Path("configs/bench.rpi5.example.yaml")

    config = load_yaml_config(config_path)
    uart_config = config["hardware"]["uart"].copy()

    # Explicit port until USB discovery is implemented
    uart_config["port"] = "/dev/serial/by-id/test-uart"

    adapter = create_uart_adapter(uart_config)

    assert isinstance(adapter, RealSerialAdapter)
    assert adapter.port == "/dev/serial/by-id/test-uart"
    assert adapter.baudrate == 115200
    assert adapter._serial is None


def test_create_relay_adapter_from_yaml_auto_discovery() -> None:
    config_path = Path("configs/bench.rpi5.example.yaml")

    config = load_yaml_config(config_path)
    relay_config = config["hardware"]["relay"]

    with patch(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        return_value="/dev/ttyUSB-test",
    ) as mock_discovery:
        adapter = create_relay_adapter(relay_config)

    mock_discovery.assert_called_once_with(
        vid=0x1A86,
        pid=0x7523,
    )

    assert isinstance(adapter, RealRelayAdapter)
    assert adapter.port == "/dev/ttyUSB-test"
    assert adapter._serial is None


def test_create_relay_adapter_from_yaml_with_explicit_port() -> None:
    config_path = Path("configs/bench.rpi5.example.yaml")

    config = load_yaml_config(config_path)
    relay_config = config["hardware"]["relay"].copy()

    # Simulate a resolved USB device path.
    relay_config["port"] = "/dev/serial/by-id/test-relay"

    adapter = create_relay_adapter(relay_config)

    assert isinstance(adapter, RealRelayAdapter)
    assert adapter.port == "/dev/serial/by-id/test-relay"
    assert adapter._serial is None


def test_create_hardware_adapters_from_yaml() -> None:
    config_path = Path("configs/bench.rpi5.example.yaml")

    config = load_yaml_config(config_path)

    hardware_config = {
        "uart": {
            **config["hardware"]["uart"],
            "port": "/dev/serial/by-id/test-uart",
        },
        "relay": {
            **config["hardware"]["relay"],
            "port": "/dev/serial/by-id/test-relay",
        },
    }

    adapters = create_hardware_adapters(hardware_config)

    assert set(adapters) == {"uart", "relay"}

    assert isinstance(adapters["uart"], RealSerialAdapter)
    assert isinstance(adapters["relay"], RealRelayAdapter)

    assert adapters["uart"].port == "/dev/serial/by-id/test-uart"
    assert adapters["relay"].port == "/dev/serial/by-id/test-relay"

    assert adapters["uart"]._serial is None
    assert adapters["relay"]._serial is None


def test_create_hardware_adapters_rejects_invalid_relay_config() -> None:
    hardware_config = {
        "uart": {
            "driver": "pyserial",
            "port": "/dev/test-uart",
            "baudrate": 115200,
        },
        "relay": {
            "driver": "usb_relay",
            "port": "/dev/test-relay",
            "channels": 8,
        },
    }

    with pytest.raises(
        ValueError,
        match="LCUS-4 relay requires exactly 4 channels",
    ):
        create_hardware_adapters(hardware_config)


def test_create_hardware_adapters_rejects_invalid_uart_config() -> None:
    hardware_config = {
        "uart": {
            "driver": "unsupported_uart",
            "port": "/dev/test-uart",
            "baudrate": 115200,
        },
        "relay": {
            "driver": "usb_relay",
            "port": "/dev/test-relay",
            "channels": 4,
        },
    }

    with pytest.raises(
        ValueError,
        match="Unsupported UART driver: unsupported_uart",
    ):
        create_hardware_adapters(hardware_config)


def test_create_uart_adapter_from_yaml_auto_discovers_port() -> None:
    config_path = Path("configs/bench.rpi5.example.yaml")

    config = load_yaml_config(config_path)
    uart_config = config["hardware"]["uart"]

    assert uart_config["port"] == "auto"
    assert uart_config["vid"] == 0x0403
    assert uart_config["pid"] == 0x6001
    assert uart_config["serial_number"] == "A5069RR4"

    with patch(
        "embedded_hil.discovery.serial.find_serial_port",
        return_value="/dev/cu.usbserial-FT232R",
    ) as mock_discovery:
        adapter = create_uart_adapter(uart_config)

    mock_discovery.assert_called_once_with(
        vid=0x0403,
        pid=0x6001,
        serial_number="A5069RR4",
    )

    assert isinstance(adapter, RealSerialAdapter)
    assert adapter.port == "/dev/cu.usbserial-FT232R"
    assert adapter.baudrate == 115200
    assert adapter._serial is None


def test_create_uart_adapter_auto_discovers_serial_port() -> None:
    config = {
        "driver": "pyserial",
        "port": "auto",
        "baudrate": 115200,
        "vid": 0x0403,
        "pid": 0x6001,
    }

    with patch(
        "embedded_hil.discovery.serial.find_serial_port",
        return_value="/dev/cu.usbserial-FT232R",
    ) as mock_discovery:
        adapter = create_uart_adapter(config)

    mock_discovery.assert_called_once_with(
        vid=0x0403,
        pid=0x6001,
    )

    assert isinstance(adapter, RealSerialAdapter)
    assert adapter.port == "/dev/cu.usbserial-FT232R"
    assert adapter.baudrate == 115200
    assert adapter._serial is None


def test_create_uart_adapter_auto_discovers_by_serial_number() -> None:
    config = {
        "driver": "pyserial",
        "port": "auto",
        "baudrate": 115200,
        "vid": 0x0403,
        "pid": 0x6001,
        "serial_number": "FT654321",
    }

    with patch(
        "embedded_hil.discovery.serial.find_serial_port",
        return_value="/dev/cu.usbserial-002",
    ) as mock_discovery:
        adapter = create_uart_adapter(config)

    mock_discovery.assert_called_once_with(
        vid=0x0403,
        pid=0x6001,
        serial_number="FT654321",
    )

    assert isinstance(adapter, RealSerialAdapter)
    assert adapter.port == "/dev/cu.usbserial-002"
    assert adapter.baudrate == 115200
    assert adapter._serial is None


def test_create_uart_adapter_rejects_missing_usb_device() -> None:
    config = {
        "driver": "pyserial",
        "port": "auto",
        "baudrate": 115200,
        "vid": 0x0403,
        "pid": 0x6001,
    }

    with patch(
        "embedded_hil.discovery.serial.find_serial_port",
        return_value=None,
    ) as mock_discovery:
        with pytest.raises(
            ValueError,
            match="UART device not found for configured VID/PID",
        ):
            create_uart_adapter(config)

    mock_discovery.assert_called_once_with(
        vid=0x0403,
        pid=0x6001,
    )


def test_create_hardware_adapters_with_camera() -> None:
    """Factory creates UART, relay and optional camera lazily."""
    from embedded_hil.adapters.real.camera import RealCameraAdapter
    from embedded_hil.adapters.real.relay import RealRelayAdapter
    from embedded_hil.adapters.real.serial import RealSerialAdapter
    from embedded_hil.config.factory import create_hardware_adapters

    config = {
        "uart": {
            "driver": "pyserial",
            "port": "/dev/ttyUSB0",
            "baudrate": 115200,
        },
        "relay": {
            "driver": "usb_relay",
            "port": "/dev/ttyUSB1",
            "channels": 4,
        },
        "camera": {
            "driver": "picamera2",
            "width": 1280,
            "height": 720,
            "camera_index": 0,
        },
    }

    adapters = create_hardware_adapters(config)

    assert set(adapters) == {"uart", "relay", "camera"}

    assert isinstance(adapters["uart"], RealSerialAdapter)
    assert isinstance(adapters["relay"], RealRelayAdapter)
    assert isinstance(adapters["camera"], RealCameraAdapter)

    camera = adapters["camera"]
    assert camera.width == 1280
    assert camera.height == 720
    assert camera.camera_index == 0
    assert camera._camera is None
    assert camera._is_open is False


def test_create_hardware_adapters_from_yaml_auto_discovery() -> None:
    """Create all hardware adapters from YAML without opening devices."""
    from embedded_hil.adapters.real.camera import RealCameraAdapter
    from embedded_hil.adapters.real.distance_emulator import (
        RealDistanceEmulatorAdapter,
    )

    config = load_yaml_config(
        Path("configs/bench.rpi5.example.yaml")
    )

    validate_bench_config(config)

    def fake_discovery(
        vid: int,
        pid: int,
        serial_number: str | None = None,
    ) -> str:
        if (vid, pid) == (0x0403, 0x6001):
            assert serial_number == "A5069RR4"
        else:
            assert serial_number is None

        ports = {
            (0x0403, 0x6001): "/dev/ttyUSB-uart",
            (0x1A86, 0x7523): "/dev/ttyUSB-relay",
        }
        return ports[(vid, pid)]

    with patch(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        side_effect=fake_discovery,
    ) as mock_discovery:
        adapters = create_hardware_adapters(config["hardware"])

    assert set(adapters) == {
        "uart",
        "relay",
        "camera",
        "distance_emulator",
    }

    assert isinstance(adapters["uart"], RealSerialAdapter)
    assert isinstance(adapters["relay"], RealRelayAdapter)
    assert isinstance(adapters["camera"], RealCameraAdapter)

    assert adapters["uart"].port == "/dev/ttyUSB-uart"
    assert adapters["relay"].port == "/dev/ttyUSB-relay"

    assert adapters["uart"]._serial is None
    assert adapters["relay"]._serial is None

    camera = adapters["camera"]
    assert camera.width == 640
    assert camera.height == 480
    assert camera.autofocus is True
    assert camera._camera is None

    distance_emulator = adapters["distance_emulator"]

    assert isinstance(
        distance_emulator,
        RealDistanceEmulatorAdapter,
    )

    assert distance_emulator.is_running is False
    assert distance_emulator._client.port == "/dev/ttyACM0"
    assert distance_emulator._client.baudrate == 115200
    assert distance_emulator._client.timeout == 3.0
    assert distance_emulator._client._serial is None

    assert mock_discovery.call_count == 2


def test_hardware_factory_adapters_with_hil_session() -> None:
    """Verify factory adapters work with HILSession lifecycle."""
    from unittest.mock import patch

    from embedded_hil.core.hil_session import HILSession

    config = {
        "uart": {
            "driver": "pyserial",
            "port": "/dev/test-uart",
            "baudrate": 115200,
        },
        "relay": {
            "driver": "usb_relay",
            "port": "/dev/test-relay",
            "channels": 4,
        },
        "camera": {
            "driver": "picamera2",
            "width": 640,
            "height": 480,
        },
    }

    adapters = create_hardware_adapters(config)

    uart = adapters["uart"]
    relay = adapters["relay"]
    camera = adapters["camera"]

    assert isinstance(uart, RealSerialAdapter)
    assert isinstance(relay, RealRelayAdapter)
    assert isinstance(camera, RealCameraAdapter)

    events: list[str] = []

    def record(event: str):
        def callback() -> None:
            events.append(event)
        return callback

    with (
        patch.object(adapters["uart"], "open", record("uart.open")),
        patch.object(adapters["uart"], "close", record("uart.close")),
        patch.object(adapters["relay"], "open", record("relay.open")),
        patch.object(adapters["relay"], "all_off", record("relay.all_off")),
        patch.object(adapters["relay"], "close", record("relay.close")),
        patch.object(adapters["camera"], "open", record("camera.open")),
        patch.object(adapters["camera"], "close", record("camera.close")),
    ):
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
        ):
            assert events == [
                "uart.open",
                "relay.open",
                "camera.open",
            ]

    assert events == [
        "uart.open",
        "relay.open",
        "camera.open",
        "camera.close",
        "relay.all_off",
        "relay.close",
        "uart.close",
    ]


def test_distance_emulator_auto_discovery_from_yaml(
    tmp_path: Path,
) -> None:
    """Create a distance emulator from YAML using USB discovery."""
    from embedded_hil.adapters.real.distance_emulator import (
        RealDistanceEmulatorAdapter,
    )

    config_path = tmp_path / "bench.yaml"

    config_path.write_text(
        """
hardware:
  uart:
    driver: pyserial
    port: /dev/test-uart
    baudrate: 115200
  relay:
    driver: usb_relay
    port: /dev/test-relay
    channels: 4
  distance_emulator:
    driver: pico_hcsr04
    port: auto
    vid: 0x2E8A
    pid: 0x0005
    serial_number: PICO-TEST-001
    baudrate: 230400
    timeout: 1.5
""",
        encoding="utf-8",
    )

    config = load_yaml_config(config_path)

    validate_bench_config(config)

    with patch(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        return_value="/dev/ttyACM-discovered",
    ) as mock_discovery:
        adapters = create_hardware_adapters(config["hardware"])

    mock_discovery.assert_called_once_with(
        vid=0x2E8A,
        pid=0x0005,
        serial_number="PICO-TEST-001",
    )

    assert set(adapters) == {
        "uart",
        "relay",
        "distance_emulator",
    }

    emulator = adapters["distance_emulator"]

    assert isinstance(emulator, RealDistanceEmulatorAdapter)
    assert emulator._client.port == "/dev/ttyACM-discovered"
    assert emulator._client.baudrate == 230400
    assert emulator._client.timeout == 1.5
    assert emulator._client._serial is None
    assert emulator.is_running is False


def test_invalid_distance_emulator_yaml_rejected_before_factory(
    tmp_path: Path,
) -> None:
    """Reject invalid emulator configuration before hardware creation."""
    config_path = tmp_path / "bench.yaml"

    config_path.write_text(
        """
hardware:
  uart:
    driver: pyserial
    port: auto
    baudrate: 115200
    vid: 0x0403
    pid: 0x6001
  relay:
    driver: usb_relay
    port: /dev/test-relay
    channels: 4
  distance_emulator:
    driver: pico_hcsr04
    port: auto
    vid: 0x2E8A
    pid: 0x0005
    timeout: -1.0
""",
        encoding="utf-8",
    )

    config = load_yaml_config(config_path)

    with (
        patch(
            "embedded_hil.config.factory.serial_discovery.find_serial_port"
        ) as mock_discovery,
        patch(
            "embedded_hil.config.factory.PicoUsbClient"
        ) as mock_client,
    ):
        with pytest.raises(
            ValueError,
            match="Invalid distance emulator timeout",
        ):
            validate_bench_config(config)
            create_hardware_adapters(config["hardware"])

    mock_discovery.assert_not_called()
    mock_client.assert_not_called()


def test_hardware_factory_adapters_with_distance_emulator_session() -> None:
    """Verify factory-created adapters integrate with HILSession."""
    config = {
        "uart": {
            "driver": "pyserial",
            "port": "/dev/test-uart",
            "baudrate": 115200,
        },
        "relay": {
            "driver": "usb_relay",
            "port": "/dev/test-relay",
            "channels": 4,
        },
        "camera": {
            "driver": "picamera2",
            "width": 640,
            "height": 480,
        },
        "distance_emulator": {
            "driver": "pico_hcsr04",
            "port": "/dev/test-emulator",
            "baudrate": 115200,
            "timeout": 3.0,
        },
    }

    adapters = create_hardware_adapters(config)

    assert set(adapters) == {
        "uart",
        "relay",
        "camera",
        "distance_emulator",
    }

    uart = adapters["uart"]
    relay = adapters["relay"]
    camera = adapters["camera"]
    emulator = adapters["distance_emulator"]

    assert isinstance(uart, RealSerialAdapter)
    assert isinstance(relay, RealRelayAdapter)
    assert isinstance(camera, RealCameraAdapter)
    assert isinstance(emulator, RealDistanceEmulatorAdapter)

    events: list[str] = []

    def record(event: str):
        def callback() -> None:
            events.append(event)

        return callback

    with (
        patch.object(uart, "open", record("uart.open")),
        patch.object(uart, "close", record("uart.close")),
        patch.object(emulator, "start", record("emulator.start")),
        patch.object(emulator, "stop", record("emulator.stop")),
        patch.object(relay, "open", record("relay.open")),
        patch.object(relay, "all_off", record("relay.all_off")),
        patch.object(relay, "close", record("relay.close")),
        patch.object(camera, "open", record("camera.open")),
        patch.object(camera, "close", record("camera.close")),
    ):
        assert events == []

        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ) as session:
            assert session.uart is uart
            assert session.relay is relay
            assert session.camera is camera
            assert session.distance_emulator is emulator

            assert events == [
                "uart.open",
                "emulator.start",
                "relay.open",
                "camera.open",
            ]

        assert events == [
            "uart.open",
            "emulator.start",
            "relay.open",
            "camera.open",
            "camera.close",
            "relay.all_off",
            "relay.close",
            "emulator.stop",
            "uart.close",
        ]


def test_configuration_driven_hil_session_with_distance_emulator(
    tmp_path: Path,
) -> None:
    """Verify YAML-driven HILSession and real emulator lifecycle."""
    config_path = tmp_path / "bench.yaml"

    config_path.write_text(
        """
hardware:
  uart:
    driver: pyserial
    port: /dev/test-uart
    baudrate: 115200
  relay:
    driver: usb_relay
    port: /dev/test-relay
    channels: 4
  camera:
    driver: picamera2
    width: 640
    height: 480
  distance_emulator:
    driver: pico_hcsr04
    port: auto
    vid: 0x2E8A
    pid: 0x0005
    serial_number: PICO-TEST-001
    baudrate: 230400
    timeout: 1.5
""",
        encoding="utf-8",
    )

    # Load and validate the bench configuration.
    config = load_yaml_config(config_path)
    validate_bench_config(config)

    # Resolve the emulator port and create hardware adapters.
    with patch(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        return_value="/dev/ttyACM-discovered",
    ) as discovery:
        adapters = create_hardware_adapters(config["hardware"])

    discovery.assert_called_once_with(
        vid=0x2E8A,
        pid=0x0005,
        serial_number="PICO-TEST-001",
    )

    assert set(adapters) == {
        "uart",
        "relay",
        "camera",
        "distance_emulator",
    }

    uart = adapters["uart"]
    relay = adapters["relay"]
    camera = adapters["camera"]
    emulator = adapters["distance_emulator"]

    assert isinstance(uart, RealSerialAdapter)
    assert isinstance(relay, RealRelayAdapter)
    assert isinstance(camera, RealCameraAdapter)
    assert isinstance(emulator, RealDistanceEmulatorAdapter)

    client = emulator._client

    assert client.port == "/dev/ttyACM-discovered"
    assert client.baudrate == 230400
    assert client.timeout == 1.5
    assert emulator.is_running is False

    events: list[str] = []

    def record(event: str):
        def callback() -> None:
            events.append(event)

        return callback

    def get_version() -> tuple[str, int]:
        events.append("pico.get_version")
        return ("1.0.0", 1)

    def set_distance(distance_mm: int) -> None:
        events.append(f"pico.set_distance:{distance_mm}")

    # Mock hardware boundaries, preserving emulator logic.
    with (
        patch.object(uart, "open", record("uart.open")),
        patch.object(uart, "close", record("uart.close")),
        patch.object(relay, "open", record("relay.open")),
        patch.object(relay, "all_off", record("relay.all_off")),
        patch.object(relay, "close", record("relay.close")),
        patch.object(camera, "open", record("camera.open")),
        patch.object(camera, "close", record("camera.close")),
        patch.object(client, "connect", record("pico.connect")),
        patch.object(client, "close", record("pico.close")),
        patch.object(client, "get_version", get_version),
        patch.object(client, "set_no_echo", record("pico.set_no_echo")),
        patch.object(client, "set_distance", set_distance),
    ):
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ) as session:
            assert session.distance_emulator is emulator
            assert emulator.is_running is True

            assert events == [
                "uart.open",
                "pico.connect",
                "pico.get_version",
                "pico.set_no_echo",
                "relay.open",
                "camera.open",
            ]

            # Exercise the real distance emulator adapter.
            session.distance_emulator.set_distance(1000)
            session.distance_emulator.reset()

            assert emulator.is_running is True

            session.distance_emulator.set_distance(2000)

            assert events[-3:] == [
                "pico.set_distance:1000",
                "pico.set_no_echo",
                "pico.set_distance:2000",
            ]

        # Verify complete initialization, operation and cleanup.
        assert events == [
            "uart.open",
            "pico.connect",
            "pico.get_version",
            "pico.set_no_echo",
            "relay.open",
            "camera.open",
            "pico.set_distance:1000",
            "pico.set_no_echo",
            "pico.set_distance:2000",
            "camera.close",
            "relay.all_off",
            "relay.close",
            "pico.set_no_echo",
            "pico.close",
            "uart.close",
        ]

        assert emulator.is_running is False

        with pytest.raises(RuntimeError, match="Emulator is not running"):
            emulator.set_distance(1000)
