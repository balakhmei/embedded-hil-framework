import pytest

from embedded_hil.adapters.fake.serial import FakeSerialAdapter
from embedded_hil.adapters.fake.camera import FakeCameraAdapter
from embedded_hil.adapters.fake.relay import FakeRelayAdapter
from embedded_hil.adapters.fake.distance_emulator import (
    FakeDistanceEmulatorAdapter,
)
from embedded_hil.core.device_manager import DeviceManager
from embedded_hil.core.hil_session import HILSession
from embedded_hil.core.frame import Frame


def test_hil_session_cleanup():
    uart = FakeSerialAdapter()

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )

    camera = FakeCameraAdapter(frame)

    with DeviceManager() as manager:
        manager.register_cleanup(uart.close)
        uart.open()

        manager.register_cleanup(camera.close)
        camera.open()

        assert uart.is_open is True
        assert camera.is_open is True

    assert uart.is_open is False
    assert camera.is_open is False

def test_hil_session_with_relay():
    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)

    with DeviceManager() as manager:
        manager.register_cleanup(uart.close)
        uart.open()

        manager.register_cleanup(relay.all_off)
        relay.set_channel(1, True)

        manager.register_cleanup(camera.close)
        camera.open()

        assert uart.is_open is True
        assert relay.get_channel(1) is True
        assert camera.is_open is True

    assert uart.is_open is False
    assert relay.get_channel(1) is False
    assert camera.is_open is False

def test_hil_session_cleanup_after_camera_failure():
    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)

    with pytest.raises(RuntimeError, match="Camera capture failed"):
        with DeviceManager() as manager:
            manager.register_cleanup(uart.close)
            uart.open()

            manager.register_cleanup(relay.all_off)
            relay.set_channel(1, True)

            manager.register_cleanup(camera.close)
            camera.open()

            assert uart.is_open
            assert relay.get_channel(1)
            assert camera.is_open

            raise RuntimeError("Camera capture failed")

    assert camera.is_open is False
    assert relay.get_channel(1) is False
    assert uart.is_open is False

def test_hil_session_full_lifecycle_with_distance_emulator() -> None:
    """Verify coordinated adapter operations and automatic cleanup."""
    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter(channels=4)
    emulator = FakeDistanceEmulatorAdapter()

    frame = Frame(
        data=b"\x00\xff\x00",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)

    uart.response = b"OK\n"

    assert uart.is_open is False
    assert camera.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None

    with HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
        distance_emulator=emulator,
    ) as session:
        assert uart.is_open is True
        assert camera.is_open is True
        assert emulator.is_running is True

        # Configure the simulated sensor.
        assert session.distance_emulator is not None
        session.distance_emulator.set_distance(1000)

        assert emulator.distance_mm == 1000

        # Activate relay channels.
        session.relay.set_channel(1, True)
        session.relay.set_channel(3, True)

        assert relay.get_channel(1) is True
        assert relay.get_channel(2) is False
        assert relay.get_channel(3) is True
        assert relay.get_channel(4) is False

        # Simulate UART communication with the DUT.
        session.uart.write(b"STATUS\n")

        assert uart.written_data == [b"STATUS\n"]
        assert session.uart.read(3) == b"OK\n"
        assert uart.response == b""

        # Capture a simulated camera frame.
        captured_frame = session.camera.capture()

        assert captured_frame is frame
        assert captured_frame.data == b"\x00\xff\x00"
        assert captured_frame.width == 1
        assert captured_frame.height == 1
        assert captured_frame.encoding == "RGB"

    # Verify automatic cleanup.
    assert uart.is_open is False
    assert camera.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None

    for channel in range(1, 5):
        assert relay.get_channel(channel) is False

    # Verify that inactive adapters reject operations.
    with pytest.raises(RuntimeError, match="Serial port is closed"):
        uart.write(b"STATUS\n")

    with pytest.raises(RuntimeError, match="Serial port is closed"):
        uart.read(3)

    with pytest.raises(RuntimeError, match="Camera is closed"):
        camera.capture()

    with pytest.raises(RuntimeError, match="Emulator is not running"):
        emulator.set_distance(1000)

def test_hil_session_runtime_failure_with_all_adapters() -> None:
    """Verify integrated adapter cleanup after a camera capture failure."""

    capture_error = RuntimeError("Camera capture failed")

    class FailingCameraAdapter(FakeCameraAdapter):
        def capture(self) -> Frame:
            super().capture()
            raise capture_error

    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter(channels=4)
    emulator = FakeDistanceEmulatorAdapter()

    frame = Frame(
        data=b"\x00\xff\x00",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FailingCameraAdapter(frame)

    uart.response = b"OK\n"

    with pytest.raises(
        RuntimeError,
        match="Camera capture failed",
    ) as exc_info:
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ) as session:
            assert uart.is_open is True
            assert camera.is_open is True
            assert emulator.is_running is True

            # Configure the simulated sensor.
            assert session.distance_emulator is not None
            session.distance_emulator.set_distance(1500)

            assert emulator.distance_mm == 1500

            # Activate relay channels.
            session.relay.set_channel(2, True)
            session.relay.set_channel(4, True)

            assert relay.get_channel(2) is True
            assert relay.get_channel(4) is True

            # Perform UART communication.
            session.uart.write(b"STATUS\n")

            assert uart.written_data == [b"STATUS\n"]
            assert session.uart.read(3) == b"OK\n"
            assert uart.response == b""

            # Trigger a runtime failure.
            session.camera.capture()

            pytest.fail("Camera capture should have failed")

    # Verify preservation of the original exception.
    assert exc_info.value is capture_error

    # Verify automatic cleanup of all adapters.
    assert uart.is_open is False
    assert camera.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None

    for channel in range(1, 5):
        assert relay.get_channel(channel) is False

    # Verify that completed UART operations are preserved.
    assert uart.written_data == [b"STATUS\n"]
