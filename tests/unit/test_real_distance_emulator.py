import pytest

import serial

from unittest.mock import MagicMock, call

from embedded_hil.adapters.real.distance_emulator import (
    RealDistanceEmulatorAdapter,
)
from embedded_hil.adapters.real.pico_usb_client import PicoUsbClient


def test_constructor_does_not_connect() -> None:
    client = MagicMock(spec=PicoUsbClient)

    emulator = RealDistanceEmulatorAdapter(client)

    assert emulator._client is client
    assert emulator.is_running is False
    assert client.mock_calls == []


def test_start_connects_and_initializes_emulator() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
    ]


def test_repeated_start_resets_emulator_without_reconnect() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()
    emulator.start()

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
    ]


def test_start_handles_connection_failure() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.connect.side_effect = serial.SerialException(
        "USB connection failed"
    )

    emulator = RealDistanceEmulatorAdapter(client)

    with pytest.raises(
        serial.SerialException,
        match="USB connection failed",
    ):
        emulator.start()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
    ]


def test_start_rejects_unsupported_protocol_version() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("2.0.0", 2)

    emulator = RealDistanceEmulatorAdapter(client)

    with pytest.raises(
        RuntimeError,
        match="Unsupported Pico protocol version: 2",
    ):
        emulator.start()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.close(),
    ]


def test_start_handles_handshake_failure() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.side_effect = TimeoutError(
        "Pico VERSION response timeout"
    )

    emulator = RealDistanceEmulatorAdapter(client)

    with pytest.raises(
        TimeoutError,
        match="Pico VERSION response timeout",
    ):
        emulator.start()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.close(),
    ]


def test_start_handles_no_echo_initialization_failure() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)
    client.set_no_echo.side_effect = TimeoutError(
        "Pico NO_ECHO response timeout"
    )

    emulator = RealDistanceEmulatorAdapter(client)

    with pytest.raises(
        TimeoutError,
        match="Pico NO_ECHO response timeout",
    ):
        emulator.start()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.close(),
    ]


def test_start_preserves_original_error_when_cleanup_fails() -> None:
    client = MagicMock(spec=PicoUsbClient)

    start_error = TimeoutError(
        "Pico VERSION response timeout"
    )
    cleanup_error = serial.SerialException(
        "USB close failed"
    )

    client.get_version.side_effect = start_error
    client.close.side_effect = cleanup_error

    emulator = RealDistanceEmulatorAdapter(client)

    with pytest.raises(TimeoutError) as exc_info:
        emulator.start()

    assert exc_info.value is start_error
    assert exc_info.value.__cause__ is cleanup_error
    assert emulator.is_running is False

    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.close(),
    ]


def test_repeated_start_handles_no_echo_failure() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    client.set_no_echo.side_effect = TimeoutError(
        "Pico NO_ECHO response timeout"
    )

    with pytest.raises(
        TimeoutError,
        match="Pico NO_ECHO response timeout",
    ):
        emulator.start()

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
    ]


def test_stop_disables_emulator_and_closes_connection() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()
    emulator.stop()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
        call.close(),
    ]


def test_stop_does_nothing_when_inactive() -> None:
    client = MagicMock(spec=PicoUsbClient)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.stop()

    assert emulator.is_running is False
    assert client.mock_calls == []


def test_repeated_stop_does_not_close_connection_twice() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()
    emulator.stop()
    emulator.stop()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
        call.close(),
    ]


def test_stop_closes_connection_when_no_echo_fails() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    client.set_no_echo.side_effect = TimeoutError(
        "Pico NO_ECHO response timeout"
    )

    with pytest.raises(
        TimeoutError,
        match="Pico NO_ECHO response timeout",
    ):
        emulator.stop()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
        call.close(),
    ]


def test_stop_handles_connection_close_failure() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    client.close.side_effect = serial.SerialException(
        "USB close failed"
    )

    with pytest.raises(
        serial.SerialException,
        match="USB close failed",
    ):
        emulator.stop()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
        call.close(),
    ]


def test_stop_preserves_original_error_when_cleanup_fails() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    stop_error = TimeoutError(
        "Pico NO_ECHO response timeout"
    )
    cleanup_error = serial.SerialException(
        "USB close failed"
    )

    client.set_no_echo.side_effect = stop_error
    client.close.side_effect = cleanup_error

    with pytest.raises(TimeoutError) as exc_info:
        emulator.stop()

    assert exc_info.value is stop_error
    assert exc_info.value.__cause__ is cleanup_error
    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
        call.close(),
    ]


def test_stop_closes_connection_on_keyboard_interrupt() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    client.set_no_echo.side_effect = KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        emulator.stop()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
        call.close(),
    ]


def test_start_closes_connection_on_keyboard_interrupt() -> None:
    client = MagicMock(spec=PicoUsbClient)

    client.get_version.side_effect = KeyboardInterrupt()

    emulator = RealDistanceEmulatorAdapter(client)

    with pytest.raises(KeyboardInterrupt):
        emulator.start()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.close(),
    ]


def test_start_closes_connection_on_no_echo_keyboard_interrupt() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    client.set_no_echo.side_effect = KeyboardInterrupt()

    emulator = RealDistanceEmulatorAdapter(client)

    with pytest.raises(KeyboardInterrupt):
        emulator.start()

    assert emulator.is_running is False
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.close(),
    ]


def test_reset_disables_echo_without_closing_connection() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()
    emulator.reset()

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
    ]


def test_reset_does_nothing_when_inactive() -> None:
    client = MagicMock(spec=PicoUsbClient)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.reset()

    assert emulator.is_running is False
    assert client.mock_calls == []


def test_repeated_reset_does_not_reconnect() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()
    emulator.reset()
    emulator.reset()

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
        call.set_no_echo(),
    ]


def test_reset_preserves_running_state_on_failure() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    client.set_no_echo.side_effect = TimeoutError(
        "Pico NO_ECHO response timeout"
    )

    with pytest.raises(
        TimeoutError,
        match="Pico NO_ECHO response timeout",
    ):
        emulator.reset()

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
    ]


def test_set_distance_delegates_to_client() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()
    emulator.set_distance(500)

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_distance(500),
    ]


def test_set_distance_rejects_inactive_emulator() -> None:
    client = MagicMock(spec=PicoUsbClient)

    emulator = RealDistanceEmulatorAdapter(client)

    with pytest.raises(
        RuntimeError,
        match="Emulator is not running",
    ):
        emulator.set_distance(500)

    assert emulator.is_running is False
    assert client.mock_calls == []


@pytest.mark.parametrize(
    "distance_mm",
    [500.5, "500", True, False, None],
)
def test_set_distance_rejects_invalid_types(
    distance_mm: object,
) -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    with pytest.raises(
        ValueError,
        match="Distance must be an integer in mm",
    ):
        emulator.set_distance(distance_mm)  # type: ignore[arg-type]

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
    ]


@pytest.mark.parametrize(
    "distance_mm",
    [-100, 0, 19, 4001, 5000],
)
def test_set_distance_rejects_invalid_range(
    distance_mm: int,
) -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    with pytest.raises(
        ValueError,
        match="Distance must be between 20 and 4000 mm",
    ):
        emulator.set_distance(distance_mm)

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
    ]


@pytest.mark.parametrize("distance_mm", [20, 4000])
def test_set_distance_accepts_boundary_values(
    distance_mm: int,
) -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()
    emulator.set_distance(distance_mm)

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_distance(distance_mm),
    ]


def test_set_distance_preserves_running_state_on_failure() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    client.set_distance.side_effect = TimeoutError(
        "Pico DISTANCE response timeout"
    )

    with pytest.raises(
        TimeoutError,
        match="Pico DISTANCE response timeout",
    ):
        emulator.set_distance(500)

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_distance(500),
    ]


def test_complete_emulator_lifecycle() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    assert emulator.is_running is False

    emulator.start()
    assert emulator.is_running is True

    emulator.set_distance(500)
    assert emulator.is_running is True

    emulator.reset()
    assert emulator.is_running is True

    emulator.stop()
    assert emulator.is_running is False

    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_distance(500),
        call.set_no_echo(),
        call.set_no_echo(),
        call.close(),
    ]


def test_emulator_can_restart_after_stop() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()
    assert emulator.is_running is True

    emulator.stop()
    assert emulator.is_running is False

    emulator.start()
    assert emulator.is_running is True

    emulator.set_distance(1000)
    assert emulator.is_running is True

    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
        call.close(),
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_distance(1000),
    ]


def test_emulator_supports_repeated_distance_updates() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    emulator.set_distance(1500)
    emulator.set_distance(1000)
    emulator.set_distance(500)

    assert emulator.is_running is True
    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_distance(1500),
        call.set_distance(1000),
        call.set_distance(500),
    ]


def test_emulator_recovers_after_distance_timeout() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    client.set_distance.side_effect = [
        None,
        TimeoutError("Pico DISTANCE response timeout"),
        None,
    ]

    emulator = RealDistanceEmulatorAdapter(client)

    emulator.start()

    emulator.set_distance(1500)
    assert emulator.is_running is True

    with pytest.raises(
        TimeoutError,
        match="Pico DISTANCE response timeout",
    ):
        emulator.set_distance(1000)

    assert emulator.is_running is True

    emulator.set_distance(500)
    assert emulator.is_running is True

    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_distance(1500),
        call.set_distance(1000),
        call.set_distance(500),
    ]


def test_set_distance_rejects_integer_subclass() -> None:
    class CustomInt(int):
        pass

    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)
    emulator.start()

    with pytest.raises(
        ValueError,
        match="Distance must be an integer in mm",
    ):
        emulator.set_distance(CustomInt(500))

    assert emulator.is_running is True

    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
    ]


@pytest.mark.parametrize(
    "distance_mm",
    [500, 0, 4001, True, "500", None],
)
def test_set_distance_prioritizes_running_state_validation(
    distance_mm: object,
) -> None:
    client = MagicMock(spec=PicoUsbClient)

    emulator = RealDistanceEmulatorAdapter(client)

    with pytest.raises(
        RuntimeError,
        match="Emulator is not running",
    ):
        emulator.set_distance(distance_mm)  # type: ignore[arg-type]

    assert emulator.is_running is False
    assert client.mock_calls == []


def test_reset_preserves_running_state_on_keyboard_interrupt() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)
    emulator.start()

    client.set_no_echo.side_effect = KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        emulator.reset()

    assert emulator.is_running is True

    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_no_echo(),
    ]


def test_set_distance_preserves_running_state_on_keyboard_interrupt() -> None:
    client = MagicMock(spec=PicoUsbClient)
    client.get_version.return_value = ("1.0.0", 1)

    emulator = RealDistanceEmulatorAdapter(client)
    emulator.start()

    client.set_distance.side_effect = KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        emulator.set_distance(500)

    assert emulator.is_running is True

    assert client.mock_calls == [
        call.connect(),
        call.get_version(),
        call.set_no_echo(),
        call.set_distance(500),
    ]
