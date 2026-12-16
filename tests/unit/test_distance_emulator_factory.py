"""Unit tests for Distance Emulator Adapter Factory."""

import pytest

from embedded_hil.adapters.real.distance_emulator import (
    RealDistanceEmulatorAdapter,
)
from embedded_hil.adapters.real.pico_usb_client import PicoUsbClient
from embedded_hil.config.factory import create_distance_emulator_adapter


def test_distance_emulator_factory_creates_adapter() -> None:
    """Factory creates a distance emulator with an explicit port."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM0",
        "baudrate": 115200,
        "timeout": 3.0,
    }

    adapter = create_distance_emulator_adapter(config)

    assert isinstance(adapter, RealDistanceEmulatorAdapter)
    assert isinstance(adapter._client, PicoUsbClient)
    assert adapter._client.port == "/dev/ttyACM0"
    assert adapter.is_running is False
    assert adapter._client._serial is None


def test_distance_emulator_factory_explicit_port_skips_discovery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory skips USB discovery when an explicit port is provided."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM-test",
    }

    def unexpected_discovery(
        vid: int,
        pid: int,
        serial_number: str | None = None,
    ) -> str:
        pytest.fail(
            "USB discovery must not be called for an explicit port"
        )

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        unexpected_discovery,
    )

    adapter = create_distance_emulator_adapter(config)

    assert adapter._client.port == "/dev/ttyACM-test"
    assert adapter.is_running is False
    assert adapter._client._serial is None


@pytest.mark.parametrize(
    "usb_metadata",
    [
        {
            "vid": 0x2E8A,
            "pid": 0x0005,
            "serial_number": "PICO-TEST-001",
        },
        {
            "vid": -1,
            "pid": 0x10000,
            "serial_number": "",
        },
    ],
)
def test_distance_emulator_factory_explicit_port_ignores_usb_metadata(
    monkeypatch: pytest.MonkeyPatch,
    usb_metadata: dict[str, object],
) -> None:
    """Factory ignores USB metadata when an explicit port is provided."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM-test",
        **usb_metadata,
    }

    def unexpected_discovery(
        vid: int,
        pid: int,
        serial_number: str | None = None,
    ) -> str:
        pytest.fail(
            "USB discovery must not be called for an explicit port"
        )

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        unexpected_discovery,
    )

    adapter = create_distance_emulator_adapter(config)

    assert adapter._client.port == "/dev/ttyACM-test"
    assert adapter.is_running is False
    assert adapter._client._serial is None


def test_distance_emulator_factory_uses_defaults() -> None:
    """Factory applies default Pico USB client settings."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM0",
    }

    adapter = create_distance_emulator_adapter(config)

    assert adapter._client.port == "/dev/ttyACM0"
    assert adapter._client.baudrate == 115200
    assert adapter._client.timeout == 3.0
    assert adapter.is_running is False
    assert adapter._client._serial is None


def test_distance_emulator_factory_uses_custom_parameters() -> None:
    """Factory passes custom settings to the Pico USB client."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM-test",
        "baudrate": 230400,
        "timeout": 1.5,
    }

    adapter = create_distance_emulator_adapter(config)

    assert adapter._client.port == "/dev/ttyACM-test"
    assert adapter._client.baudrate == 230400
    assert adapter._client.timeout == 1.5
    assert adapter.is_running is False
    assert adapter._client._serial is None


def test_distance_emulator_factory_auto_discovers_port(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory discovers the Pico USB port by VID and PID."""
    config = {
        "driver": "pico_hcsr04",
        "port": "auto",
        "vid": 0x2E8A,
        "pid": 0x0005,
    }

    discovery_calls: list[tuple[int, int, str | None]] = []

    def fake_find_serial_port(
        vid: int,
        pid: int,
        serial_number: str | None = None,
    ) -> str:
        discovery_calls.append((vid, pid, serial_number))
        return "/dev/ttyACM-discovered"

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        fake_find_serial_port,
    )

    adapter = create_distance_emulator_adapter(config)

    assert discovery_calls == [(0x2E8A, 0x0005, None)]
    assert isinstance(adapter, RealDistanceEmulatorAdapter)
    assert adapter._client.port == "/dev/ttyACM-discovered"
    assert adapter._client.baudrate == 115200
    assert adapter._client.timeout == 3.0
    assert adapter.is_running is False
    assert adapter._client._serial is None


def test_distance_emulator_factory_auto_discovers_port_with_serial_number(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory discovers the Pico USB port by USB identity."""
    config = {
        "driver": "pico_hcsr04",
        "port": "auto",
        "vid": 0x2E8A,
        "pid": 0x0005,
        "serial_number": "PICO-TEST-001",
        "baudrate": 230400,
        "timeout": 1.5,
    }

    discovery_calls: list[tuple[int, int, str | None]] = []

    def fake_find_serial_port(
        vid: int,
        pid: int,
        serial_number: str | None = None,
    ) -> str:
        discovery_calls.append((vid, pid, serial_number))
        return "/dev/ttyACM-pico-001"

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        fake_find_serial_port,
    )

    adapter = create_distance_emulator_adapter(config)

    assert discovery_calls == [
        (0x2E8A, 0x0005, "PICO-TEST-001"),
    ]
    assert isinstance(adapter, RealDistanceEmulatorAdapter)
    assert adapter._client.port == "/dev/ttyACM-pico-001"
    assert adapter._client.baudrate == 230400
    assert adapter._client.timeout == 1.5
    assert adapter.is_running is False
    assert adapter._client._serial is None


def test_distance_emulator_factory_rejects_missing_device(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory raises an error when USB discovery finds no device."""
    config = {
        "driver": "pico_hcsr04",
        "port": "auto",
        "vid": 0x2E8A,
        "pid": 0x0005,
    }

    discovery_calls: list[tuple[int, int, str | None]] = []

    def fake_find_serial_port(
        vid: int,
        pid: int,
        serial_number: str | None = None,
    ) -> None:
        discovery_calls.append((vid, pid, serial_number))
        return None

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        fake_find_serial_port,
    )

    with pytest.raises(
        ValueError,
        match="Distance emulator device not found for configured VID/PID",
    ):
        create_distance_emulator_adapter(config)

    assert discovery_calls == [(0x2E8A, 0x0005, None)]


def test_distance_emulator_factory_rejects_multiple_matching_devices(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory propagates ambiguous USB discovery errors."""
    config = {
        "driver": "pico_hcsr04",
        "port": "auto",
        "vid": 0x2E8A,
        "pid": 0x0005,
    }

    discovery_calls: list[tuple[int, int, str | None]] = []

    discovery_error = ValueError(
        "Multiple serial devices match VID/PID"
    )

    def fake_find_serial_port(
        vid: int,
        pid: int,
        serial_number: str | None = None,
    ) -> str:
        discovery_calls.append((vid, pid, serial_number))
        raise discovery_error

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        fake_find_serial_port,
    )

    with pytest.raises(
        ValueError,
        match="Multiple serial devices match VID/PID",
    ) as exc_info:
        create_distance_emulator_adapter(config)

    assert exc_info.value is discovery_error
    assert discovery_calls == [(0x2E8A, 0x0005, None)]


@pytest.mark.parametrize(
    "invalid_config, expected_error",
    [
        (
            {"driver": "unknown_driver"},
            "Invalid distance emulator driver",
        ),
        (
            {"port": ""},
            "Invalid distance emulator port",
        ),
        (
            {"baudrate": 0},
            "Invalid distance emulator baudrate",
        ),
        (
            {"timeout": -1.0},
            "Invalid distance emulator timeout",
        ),
    ],
)
def test_distance_emulator_factory_rejects_invalid_config(
    invalid_config: dict[str, object],
    expected_error: str,
) -> None:
    """Factory rejects invalid distance emulator configuration."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM0",
        **invalid_config,
    }

    with pytest.raises(ValueError, match=expected_error):
        create_distance_emulator_adapter(config)


def test_distance_emulator_factory_validates_before_discovery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory validates configuration before USB discovery."""
    config = {
        "driver": "pico_hcsr04",
        "port": "auto",
        "vid": 0x2E8A,
        "pid": 0x0005,
        "timeout": -1.0,
    }

    def unexpected_discovery(
        vid: int,
        pid: int,
        serial_number: str | None = None,
    ) -> str:
        pytest.fail(
            "USB discovery must not run before configuration validation"
        )

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        unexpected_discovery,
    )

    with pytest.raises(
        ValueError,
        match="Invalid distance emulator timeout",
    ):
        create_distance_emulator_adapter(config)


def test_distance_emulator_factory_validates_before_client_construction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory validates configuration before creating the USB client."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM0",
        "baudrate": 0,
    }

    def unexpected_client(
        *args: object,
        **kwargs: object,
    ) -> PicoUsbClient:
        pytest.fail(
            "PicoUsbClient must not be created before configuration validation"
        )

    monkeypatch.setattr(
        "embedded_hil.config.factory.PicoUsbClient",
        unexpected_client,
    )

    with pytest.raises(
        ValueError,
        match="Invalid distance emulator baudrate",
    ):
        create_distance_emulator_adapter(config)


def test_distance_emulator_factory_does_not_open_serial_connection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory creates the adapter without opening a serial connection."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM0",
    }

    def unexpected_serial_connection(
        *args: object,
        **kwargs: object,
    ) -> None:
        pytest.fail(
            "Serial connection must not be opened during factory creation"
        )

    monkeypatch.setattr(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial",
        unexpected_serial_connection,
    )

    adapter = create_distance_emulator_adapter(config)

    assert isinstance(adapter, RealDistanceEmulatorAdapter)
    assert isinstance(adapter._client, PicoUsbClient)
    assert adapter.is_running is False
    assert adapter._client._serial is None


def test_distance_emulator_factory_auto_discovery_does_not_open_serial(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory discovers the USB port without opening a connection."""
    config = {
        "driver": "pico_hcsr04",
        "port": "auto",
        "vid": 0x2E8A,
        "pid": 0x0005,
    }

    discovery_calls: list[tuple[int, int, str | None]] = []

    def fake_find_serial_port(
        vid: int,
        pid: int,
        serial_number: str | None = None,
    ) -> str:
        discovery_calls.append((vid, pid, serial_number))
        return "/dev/ttyACM-discovered"

    def unexpected_serial_connection(
        *args: object,
        **kwargs: object,
    ) -> None:
        pytest.fail(
            "Serial connection must not be opened during auto-discovery"
        )

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        fake_find_serial_port,
    )

    monkeypatch.setattr(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial",
        unexpected_serial_connection,
    )

    adapter = create_distance_emulator_adapter(config)

    assert discovery_calls == [(0x2E8A, 0x0005, None)]
    assert isinstance(adapter, RealDistanceEmulatorAdapter)
    assert isinstance(adapter._client, PicoUsbClient)
    assert adapter._client.port == "/dev/ttyACM-discovered"
    assert adapter.is_running is False
    assert adapter._client._serial is None


def test_distance_emulator_factory_creates_independent_clients() -> None:
    """Factory creates an independent USB client for each adapter."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM0",
    }

    first_adapter = create_distance_emulator_adapter(config)
    second_adapter = create_distance_emulator_adapter(config)

    assert first_adapter is not second_adapter
    assert first_adapter._client is not second_adapter._client

    assert first_adapter._client.port == "/dev/ttyACM0"
    assert second_adapter._client.port == "/dev/ttyACM0"

    assert first_adapter.is_running is False
    assert second_adapter.is_running is False

    assert first_adapter._client._serial is None
    assert second_adapter._client._serial is None


def test_distance_emulator_factory_injects_created_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory injects the created USB client into the adapter."""
    config = {
        "driver": "pico_hcsr04",
        "port": "/dev/ttyACM-test",
        "baudrate": 230400,
        "timeout": 1.5,
    }

    expected_client = PicoUsbClient(
        port="/dev/ttyACM-test",
        baudrate=230400,
        timeout=1.5,
    )

    constructor_calls: list[tuple[str, int, float]] = []

    def fake_client_constructor(
        port: str,
        baudrate: int = 115200,
        timeout: float = 3.0,
    ) -> PicoUsbClient:
        constructor_calls.append((port, baudrate, timeout))
        return expected_client

    monkeypatch.setattr(
        "embedded_hil.config.factory.PicoUsbClient",
        fake_client_constructor,
    )

    adapter = create_distance_emulator_adapter(config)

    assert constructor_calls == [
        ("/dev/ttyACM-test", 230400, 1.5),
    ]
    assert isinstance(adapter, RealDistanceEmulatorAdapter)
    assert adapter._client is expected_client
    assert adapter.is_running is False
    assert adapter._client._serial is None
