
import pytest

from embedded_hil.adapters.real.serial import RealSerialAdapter
from embedded_hil.adapters.real.relay import RealRelayAdapter
from embedded_hil.config.factory import create_uart_adapter
from embedded_hil.config.factory import create_relay_adapter


def test_create_uart_adapter_rejects_unknown_driver() -> None:
    config = {
        "driver": "unknown_driver",
        "port": "/dev/ttyUSB0",
        "baudrate": 115200,
    }

    try:
        create_uart_adapter(config)
    except ValueError as exc:
        assert "Unsupported UART driver" in str(exc)
    else:
        raise AssertionError(
            "Expected ValueError for unsupported UART driver"
        )

def test_create_uart_adapter_with_pyserial() -> None:
    config = {
        "driver": "pyserial",
        "port": "/dev/ttyUSB0",
        "baudrate": 115200,
    }

    adapter = create_uart_adapter(config)

    assert isinstance(adapter, RealSerialAdapter)
    assert adapter.port == "/dev/ttyUSB0"
    assert adapter.baudrate == 115200
    assert adapter.timeout == 1.0
    assert adapter._serial is None

def test_create_uart_adapter_with_custom_timeout() -> None:
    config = {
        "driver": "pyserial",
        "port": "/dev/ttyUSB0",
        "baudrate": 115200,
        "timeout": 2.5,
    }

    adapter = create_uart_adapter(config)

    assert isinstance(adapter, RealSerialAdapter)
    assert adapter.timeout == 2.5
    assert adapter._serial is None

def test_create_relay_adapter_with_usb_relay() -> None:
    config = {
        "driver": "usb_relay",
        "port": "/dev/test-relay",
        "channels": 4,
    }

    adapter = create_relay_adapter(config)

    assert isinstance(adapter, RealRelayAdapter)
    assert adapter.port == "/dev/test-relay"
    assert adapter._serial is None

def test_create_relay_adapter_rejects_unknown_driver() -> None:
    config = {
        "driver": "unknown_relay",
        "port": "/dev/test-relay",
        "channels": 4,
    }

    with pytest.raises(
        ValueError,
        match="Unsupported relay driver: unknown_relay",
    ):
        create_relay_adapter(config)

def test_create_relay_adapter_auto_requires_vid_pid() -> None:
    config = {
        "driver": "usb_relay",
        "port": "auto",
        "channels": 4,
    }

    with pytest.raises(
        ValueError,
        match="Relay auto discovery requires VID and PID",
    ):
        create_relay_adapter(config)

def test_create_relay_adapter_rejects_missing_port() -> None:
    config = {
        "driver": "usb_relay",
        "channels": 4,
    }

    with pytest.raises(
        ValueError,
        match="Relay port is required",
    ):
        create_relay_adapter(config)

def test_create_relay_adapter_rejects_empty_port() -> None:
    config = {
        "driver": "usb_relay",
        "port": "",
        "channels": 4,
    }

    with pytest.raises(
        ValueError,
        match="Relay port must be a non-empty string",
    ):
        create_relay_adapter(config)

@pytest.mark.parametrize(
    "port",
    [
        "   ",
        123,
        False,
        [],
    ],
)
def test_create_relay_adapter_rejects_invalid_port(
    port: object,
) -> None:
    config = {
        "driver": "usb_relay",
        "port": port,
        "channels": 4,
    }

    with pytest.raises(
        ValueError,
        match="Relay port must be a non-empty string",
    ):
        create_relay_adapter(config)

def test_create_relay_adapter_rejects_unsupported_channel_count() -> None:
    config = {
        "driver": "usb_relay",
        "port": "/dev/test-relay",
        "channels": 8,
    }

    with pytest.raises(
        ValueError,
        match="LCUS-4 relay requires exactly 4 channels",
    ):
        create_relay_adapter(config)

@pytest.mark.parametrize(
    "channels",
    [
        0,
        1,
        2,
        4.0,
        True,
        False,
        "4",
        None,
    ],
)
def test_create_relay_adapter_rejects_invalid_channels(
    channels: object,
) -> None:
    config = {
        "driver": "usb_relay",
        "port": "/dev/test-relay",
        "channels": channels,
    }

    with pytest.raises(
        ValueError,
        match="LCUS-4 relay requires exactly 4 channels",
    ):
        create_relay_adapter(config)

def test_create_uart_adapter_rejects_auto_without_vid_pid() -> None:
    config = {
        "driver": "pyserial",
        "port": "auto",
        "baudrate": 115200,
    }

    with pytest.raises(
        ValueError,
        match="UART auto discovery requires VID and PID",
    ):
        create_uart_adapter(config)

@pytest.mark.parametrize(
    "serial_number",
    [
        123456,
        None,
        "",
        "   ",
        True,
        [],
        {},
    ],
)
def test_create_uart_adapter_rejects_invalid_serial_number(
    serial_number: object,
) -> None:
    config = {
        "driver": "pyserial",
        "port": "auto",
        "baudrate": 115200,
        "vid": 0x0403,
        "pid": 0x6001,
        "serial_number": serial_number,
    }

    with pytest.raises(
        ValueError,
        match="UART serial_number must be a non-empty string",
    ):
        create_uart_adapter(config)

@pytest.mark.parametrize(
    ("field", "invalid_value"),
    [
        ("vid", -1),
        ("vid", 0x10000),
        ("vid", "0x0403"),
        ("vid", True),
        ("pid", -1),
        ("pid", 0x10000),
        ("pid", "0x6001"),
        ("pid", None),
    ],
)
def test_create_uart_adapter_rejects_invalid_usb_id(
    field: str,
    invalid_value: object,
) -> None:
    config = {
        "driver": "pyserial",
        "port": "auto",
        "baudrate": 115200,
        "vid": 0x0403,
        "pid": 0x6001,
    }

    config[field] = invalid_value

    with pytest.raises(
        ValueError,
        match="UART VID and PID must be 16-bit integers",
    ):
        create_uart_adapter(config)

def test_create_relay_adapter_auto_device_not_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = {
        "driver": "usb_relay",
        "port": "auto",
        "vid": 0x1A86,
        "pid": 0x7523,
        "channels": 4,
    }

    def fake_find_serial_port(
        vid: int,
        pid: int,
    ) -> None:
        assert vid == 0x1A86
        assert pid == 0x7523
        return None

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        fake_find_serial_port,
    )

    with pytest.raises(
        ValueError,
        match="Relay device not found for configured VID/PID",
    ):
        create_relay_adapter(config)

def test_create_relay_adapter_auto_rejects_multiple_devices(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = {
        "driver": "usb_relay",
        "port": "auto",
        "vid": 0x1A86,
        "pid": 0x7523,
        "channels": 4,
    }

    def fake_find_serial_port(
        vid: int,
        pid: int,
    ) -> str:
        assert vid == 0x1A86
        assert pid == 0x7523
        raise ValueError(
            "Multiple serial devices match VID/PID"
        )

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        fake_find_serial_port,
    )

    with pytest.raises(
        ValueError,
        match="Multiple serial devices match VID/PID",
    ):
        create_relay_adapter(config)

@pytest.mark.parametrize(
    "vid,pid",
    [
        (-1, 0x7523),
        (0x10000, 0x7523),
        (0x1A86, -1),
        (0x1A86, 0x10000),
        (True, 0x7523),
        (0x1A86, False),
        ("0x1A86", 0x7523),
        (0x1A86, None),
        (1.5, 0x7523),
    ],
)
def test_create_relay_adapter_auto_rejects_invalid_usb_ids(
    vid: object,
    pid: object,
) -> None:
    config = {
        "driver": "usb_relay",
        "port": "auto",
        "vid": vid,
        "pid": pid,
        "channels": 4,
    }

    with pytest.raises(
        ValueError,
        match="Relay VID and PID must be 16-bit integers",
    ):
        create_relay_adapter(config)

def test_create_relay_adapter_auto_discovers_port(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = {
        "driver": "usb_relay",
        "port": "auto",
        "vid": 0x1A86,
        "pid": 0x7523,
        "channels": 4,
    }

    def fake_find_serial_port(
        vid: int,
        pid: int,
    ) -> str:
        assert vid == 0x1A86
        assert pid == 0x7523
        return "/dev/ttyUSB-test"

    monkeypatch.setattr(
        "embedded_hil.config.factory.serial_discovery.find_serial_port",
        fake_find_serial_port,
    )

    adapter = create_relay_adapter(config)

    assert isinstance(adapter, RealRelayAdapter)
    assert adapter.port == "/dev/ttyUSB-test"
    assert adapter._serial is None
