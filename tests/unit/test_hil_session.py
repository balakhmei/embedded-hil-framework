
import pytest

from embedded_hil.adapters.fake.serial import FakeSerialAdapter
from embedded_hil.adapters.fake.relay import FakeRelayAdapter
from embedded_hil.adapters.fake.camera import FakeCameraAdapter
from embedded_hil.adapters.fake.distance_emulator import FakeDistanceEmulatorAdapter
from embedded_hil.core.frame import Frame
from embedded_hil.core.hil_session import HILSession


def test_hil_session_dependencies():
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

    session = HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
    )

    assert session.uart is uart
    assert session.relay is relay
    assert session.camera is camera

def test_hil_session_lifecycle():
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

    with HILSession(uart, relay, camera) as session:
        assert session.uart.is_open is True
        assert session.camera.is_open is True

        session.relay.set_channel(1, True)
        assert session.relay.get_channel(1) is True

    assert uart.is_open is False
    assert camera.is_open is False
    assert relay.get_channel(1) is False

def test_hil_session_camera_initialization_failure():
    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )

    class FailingCamera(FakeCameraAdapter):
        def open(self) -> None:
            raise RuntimeError("Camera initialization failed")

    camera = FailingCamera(frame)

    with pytest.raises(
        RuntimeError,
        match="Camera initialization failed",
    ):
        with HILSession(uart, relay, camera):
            pytest.fail("HIL session should not start")

    assert uart.is_open is False
    assert camera.is_open is False
    assert relay.get_channel(1) is False

def test_hil_session_uart_initialization_failure():
    class FailingUART(FakeSerialAdapter):
        def open(self) -> None:
            super().open()
            raise RuntimeError("UART initialization failed")

    uart = FailingUART()
    relay = FakeRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)

    with pytest.raises(
        RuntimeError,
        match="UART initialization failed",
    ):
        with HILSession(uart, relay, camera):
            pytest.fail("HIL session should not start")

    assert uart.is_open is False
    assert camera.is_open is False
    assert relay.get_channel(1) is False

def test_hil_session_cleanup_after_runtime_failure():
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

    with pytest.raises(RuntimeError, match="Test execution failed"):
        with HILSession(uart, relay, camera) as session:
            assert uart.is_open is True
            assert camera.is_open is True

            session.relay.set_channel(1, True)
            raise RuntimeError("Test execution failed")

    assert uart.is_open is False
    assert camera.is_open is False
    assert relay.get_channel(1) is False

def test_hil_session_cleanup_continues_after_camera_failure():
    class FailingCamera(FakeCameraAdapter):
        def close(self) -> None:
            super().close()
            raise RuntimeError("Camera cleanup failed")

    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FailingCamera(frame)

    with pytest.raises(ExceptionGroup) as exc_info:
        with HILSession(uart, relay, camera) as session:
            session.relay.set_channel(1, True)

    assert uart.is_open is False
    assert relay.get_channel(1) is False
    assert camera.is_open is False

    assert len(exc_info.value.exceptions) == 1
    assert str(exc_info.value.exceptions[0]) == "Camera cleanup failed"

def test_hil_session_cleanup_when_camera_remains_open():
    class FailingCamera(FakeCameraAdapter):
        def close(self) -> None:
            raise RuntimeError("Camera close failed")

    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FailingCamera(frame)

    with pytest.raises(ExceptionGroup) as exc_info:
        with HILSession(uart, relay, camera) as session:
            session.relay.set_channel(1, True)

    assert camera.is_open is True
    assert relay.get_channel(1) is False
    assert uart.is_open is False

    assert len(exc_info.value.exceptions) == 1
    assert str(exc_info.value.exceptions[0]) == "Camera close failed"

def test_hil_session_cleanup_order() -> None:
    events: list[str] = []

    class TrackingUART(FakeSerialAdapter):
        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class TrackingRelay(FakeRelayAdapter):
        def open(self) -> None:
            events.append("relay.open")
            super().open()

        def all_off(self) -> None:
            events.append("relay.all_off")
            super().all_off()

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class TrackingCamera(FakeCameraAdapter):
        def close(self) -> None:
            events.append("camera.close")
            super().close()

    uart = TrackingUART()
    relay = TrackingRelay(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCamera(frame)

    with HILSession(uart, relay, camera):
        relay.set_channel(1, True)

    assert events == [
        "relay.open",
        "camera.close",
        "relay.all_off",
        "relay.close",
        "uart.close",
    ]

def test_hil_session_cannot_be_reused():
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

    session = HILSession(uart, relay, camera)

    with session:
        assert uart.is_open is True

    assert uart.is_open is False

    with pytest.raises(
        RuntimeError,
        match="HILSession cannot be reused",
    ):
        with session:
            pass

def test_hil_session_cannot_be_reused_after_init_failure() -> None:
    class FailingCamera(FakeCameraAdapter):
        def open(self) -> None:
            raise RuntimeError("Camera initialization failed")

    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FailingCamera(frame)

    session = HILSession(uart, relay, camera)

    with pytest.raises(
        RuntimeError,
        match="Camera initialization failed",
    ):
        with session:
            pytest.fail("Session should not start")

    assert uart.is_open is False

    with pytest.raises(
        RuntimeError,
        match="HILSession cannot be reused",
    ):
        with session:
            pytest.fail("Session must not restart")

def test_hil_session_relay_initialization_failure() -> None:
    class FailingRelay(FakeRelayAdapter):
        def open(self) -> None:
            raise RuntimeError("Relay initialization failed")

    uart = FakeSerialAdapter()
    relay = FailingRelay(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)

    with pytest.raises(
        RuntimeError,
        match="Relay initialization failed",
    ):
        with HILSession(uart, relay, camera):
            pytest.fail("HIL session should not start")

    assert uart.is_open is False
    assert camera.is_open is False
    assert relay.get_channel(1) is False

def test_hil_session_relay_open_failure_with_cleanup_error() -> None:
    class FailingRelay(FakeRelayAdapter):
        def open(self) -> None:
            raise RuntimeError("Relay initialization failed")

        def all_off(self) -> None:
            raise RuntimeError("Relay port is not open")

    uart = FakeSerialAdapter()
    relay = FailingRelay(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)

    with pytest.raises(
        RuntimeError,
        match="Relay initialization failed",
    ):
        with HILSession(uart, relay, camera):
            pytest.fail("HIL session should not start")

    assert uart.is_open is False
    assert camera.is_open is False

def test_hil_session_relay_all_off_failure_still_closes_devices() -> None:
    events: list[str] = []

    class FailingRelay(FakeRelayAdapter):
        def all_off(self) -> None:
            events.append("relay.all_off")
            raise RuntimeError("Relay all_off failed")

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class TrackingUART(FakeSerialAdapter):
        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class TrackingCamera(FakeCameraAdapter):
        def close(self) -> None:
            events.append("camera.close")
            super().close()

    uart = TrackingUART()
    relay = FailingRelay(channels=4)
    camera = TrackingCamera(
        Frame(
            data=b"",
            timestamp=0.0,
            width=1,
            height=1,
            encoding="RGB",
        )
    )

    with pytest.raises(ExceptionGroup) as exc_info:
        with HILSession(uart, relay, camera):
            pass

    assert [str(error) for error in exc_info.value.exceptions] == [
        "Relay all_off failed"
    ]

    assert events == [
        "camera.close",
        "relay.all_off",
        "relay.close",
        "uart.close",
    ]

    assert uart.is_open is False
    assert camera.is_open is False

def test_hil_session_runtime_and_relay_cleanup_failures() -> None:
    class FailingRelay(FakeRelayAdapter):
        def all_off(self) -> None:
            raise RuntimeError("Relay cleanup failed")

    uart = FakeSerialAdapter()
    relay = FailingRelay(channels=4)
    camera = FakeCameraAdapter(
        Frame(
            data=b"",
            timestamp=0.0,
            width=1,
            height=1,
            encoding="RGB",
        )
    )

    with pytest.raises(ExceptionGroup) as exc_info:
        with HILSession(uart, relay, camera):
            raise RuntimeError("HIL test execution failed")

    errors = [str(error) for error in exc_info.value.exceptions]

    assert errors == [
        "HIL test execution failed",
        "Relay cleanup failed",
    ]

    assert uart.is_open is False
    assert camera.is_open is False

def test_hil_session_default_distance_emulator() -> None:
    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter()

    frame = Frame(
    data=b"",
    timestamp=0.0,
    width=1,
    height=1,
    encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)

    session = HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
    )

    assert session.distance_emulator is None

def test_hil_session_explicit_none_distance_emulator() -> None:
    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter()

    frame = Frame(
    data=b"",
    timestamp=0.0,
    width=1,
    height=1,
    encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)

    with HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
        distance_emulator=None,
    ) as session:
        assert session.distance_emulator is None

    assert session.distance_emulator is None

def test_hil_session_distance_emulator_dependency() -> None:
    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter()

    frame = Frame(
    data=b"",
    timestamp=0.0,
    width=1,
    height=1,
    encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)
    emulator = FakeDistanceEmulatorAdapter()

    session = HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
        distance_emulator=emulator,
    )

    assert session.distance_emulator is emulator
    assert emulator.is_running is False

def test_hil_session_distance_emulator_lifecycle() -> None:
    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter()

    frame = Frame(
    data=b"",
    timestamp=0.0,
    width=1,
    height=1,
    encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)
    emulator = FakeDistanceEmulatorAdapter()

    assert emulator.is_running is False
    assert emulator.distance_mm is None

    with HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
        distance_emulator=emulator,
    ) as session:
        assert emulator.is_running is True
        assert emulator.distance_mm is None

        assert session.distance_emulator is not None
        session.distance_emulator.set_distance(1000)

        assert emulator.distance_mm == 1000

    assert emulator.is_running is False
    assert emulator.distance_mm is None

def test_hil_session_initialization_order_with_distance_emulator() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def open(self) -> None:
            events.append("uart.open")
            super().open()

    class TrackingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def start(self) -> None:
            events.append("emulator.start")
            super().start()

    class TrackingRelayAdapter(FakeRelayAdapter):
        def open(self) -> None:
            events.append("relay.open")
            super().open()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def open(self) -> None:
            events.append("camera.open")
            super().open()

    uart = TrackingSerialAdapter()
    emulator = TrackingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter()

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    assert events == []

    with HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
        distance_emulator=emulator,
    ):
        assert events == [
            "uart.open",
            "emulator.start",
            "relay.open",
            "camera.open",
        ]

def test_hil_session_cleanup_order_with_distance_emulator() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class TrackingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def stop(self) -> None:
            events.append("emulator.stop")
            super().stop()

        def reset(self) -> None:
            events.append("emulator.reset")
            super().reset()

    class TrackingRelayAdapter(FakeRelayAdapter):
        def all_off(self) -> None:
            events.append("relay.all_off")
            super().all_off()

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def close(self) -> None:
            events.append("camera.close")
            super().close()

    uart = TrackingSerialAdapter()
    emulator = TrackingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter()

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    with HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
        distance_emulator=emulator,
    ):
        assert events == []

    assert events == [
        "camera.close",
        "relay.all_off",
        "relay.close",
        "emulator.stop",
        "uart.close",
    ]

def test_hil_session_with_distance_emulator_cannot_be_reused() -> None:
    events: list[str] = []

    class TrackingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def start(self) -> None:
            events.append("emulator.start")
            super().start()

        def stop(self) -> None:
            events.append("emulator.stop")
            super().stop()

    uart = FakeSerialAdapter()
    relay = FakeRelayAdapter()

    frame = Frame(
    data=b"",
    timestamp=0.0,
    width=1,
    height=1,
    encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)
    emulator = TrackingDistanceEmulatorAdapter()

    session = HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
        distance_emulator=emulator,
    )

    with session:
        assert emulator.is_running is True

    assert emulator.is_running is False

    assert events == [
        "emulator.start",
        "emulator.stop",
    ]

    with pytest.raises(RuntimeError, match="HILSession cannot be reused"):
        with session:
            pytest.fail("Reused HILSession must not be entered")

    assert emulator.is_running is False

    assert events == [
        "emulator.start",
        "emulator.stop",
    ]

def test_hil_session_uart_failure_before_emulator_start() -> None:
    events: list[str] = []

    class FailingUART(FakeSerialAdapter):
        def open(self) -> None:
            events.append("uart.open")
            super().open()
            raise RuntimeError("UART initialization failed")

        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class TrackingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def start(self) -> None:
            events.append("emulator.start")
            super().start()

        def stop(self) -> None:
            events.append("emulator.stop")
            super().stop()

    uart = FailingUART()
    relay = FakeRelayAdapter(channels=4)
    emulator = TrackingDistanceEmulatorAdapter()

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FakeCameraAdapter(frame)

    with pytest.raises(
        RuntimeError,
        match="UART initialization failed",
    ):
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ):
            pytest.fail("HIL session should not start")

    assert events == [
        "uart.open",
        "uart.close",
    ]

    assert uart.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None
    assert camera.is_open is False

def test_hil_session_emulator_startup_failure() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def open(self) -> None:
            events.append("uart.open")
            super().open()

        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class FailingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def start(self) -> None:
            events.append("emulator.start")
            raise RuntimeError("Emulator startup failed")

        def stop(self) -> None:
            events.append("emulator.stop")
            super().stop()

    class TrackingRelayAdapter(FakeRelayAdapter):
        def open(self) -> None:
            events.append("relay.open")
            super().open()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def open(self) -> None:
            events.append("camera.open")
            super().open()

    uart = TrackingSerialAdapter()
    emulator = FailingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    with pytest.raises(
        RuntimeError,
        match="Emulator startup failed",
    ):
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ):
            pytest.fail("HIL session should not start")

    assert events == [
        "uart.open",
        "emulator.start",
        "emulator.stop",
        "uart.close",
    ]

    assert uart.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None
    assert camera.is_open is False

def test_hil_session_partial_emulator_initialization_failure() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def open(self) -> None:
            events.append("uart.open")
            super().open()

        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class FailingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def start(self) -> None:
            events.append("emulator.start")
            super().start()
            self.set_distance(1000)
            raise RuntimeError("Partial emulator initialization failed")

        def stop(self) -> None:
            events.append("emulator.stop")
            assert self.is_running is True
            assert self.distance_mm == 1000
            super().stop()

    class TrackingRelayAdapter(FakeRelayAdapter):
        def open(self) -> None:
            events.append("relay.open")
            super().open()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def open(self) -> None:
            events.append("camera.open")
            super().open()

    uart = TrackingSerialAdapter()
    emulator = FailingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    with pytest.raises(
        RuntimeError,
        match="Partial emulator initialization failed",
    ):
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ):
            pytest.fail("HIL session should not start")

    assert events == [
        "uart.open",
        "emulator.start",
        "emulator.stop",
        "uart.close",
    ]

    assert uart.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None
    assert camera.is_open is False

def test_hil_session_relay_failure_with_distance_emulator() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def open(self) -> None:
            events.append("uart.open")
            super().open()

        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class TrackingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def start(self) -> None:
            events.append("emulator.start")
            super().start()

        def stop(self) -> None:
            events.append("emulator.stop")
            assert self.is_running is True
            super().stop()

    class FailingRelayAdapter(FakeRelayAdapter):
        def open(self) -> None:
            events.append("relay.open")
            super().open()
            raise RuntimeError("Relay initialization failed")

        def close(self) -> None:
            events.append("relay.close")
            super().close()

        def all_off(self) -> None:
            events.append("relay.all_off")
            super().all_off()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def open(self) -> None:
            events.append("camera.open")
            super().open()

    uart = TrackingSerialAdapter()
    emulator = TrackingDistanceEmulatorAdapter()
    relay = FailingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    with pytest.raises(
        RuntimeError,
        match="Relay initialization failed",
    ):
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ):
            pytest.fail("HIL session should not start")

    assert events == [
        "uart.open",
        "emulator.start",
        "relay.open",
        "relay.close",
        "emulator.stop",
        "uart.close",
    ]

    assert uart.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None
    assert camera.is_open is False

def test_hil_session_camera_failure_with_distance_emulator() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def open(self) -> None:
            events.append("uart.open")
            super().open()

        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class TrackingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def start(self) -> None:
            events.append("emulator.start")
            super().start()

        def stop(self) -> None:
            events.append("emulator.stop")
            assert self.is_running is True
            super().stop()

    class TrackingRelayAdapter(FakeRelayAdapter):
        def open(self) -> None:
            events.append("relay.open")
            super().open()

        def all_off(self) -> None:
            events.append("relay.all_off")
            super().all_off()

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class FailingCameraAdapter(FakeCameraAdapter):
        def open(self) -> None:
            events.append("camera.open")
            super().open()
            raise RuntimeError("Camera initialization failed")

        def close(self) -> None:
            events.append("camera.close")
            super().close()

    uart = TrackingSerialAdapter()
    emulator = TrackingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FailingCameraAdapter(frame)

    with pytest.raises(
        RuntimeError,
        match="Camera initialization failed",
    ):
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ):
            pytest.fail("HIL session should not start")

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

    assert uart.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None
    assert camera.is_open is False

    for channel in range(1, 5):
        assert relay.get_channel(channel) is False

def test_hil_session_runtime_failure_with_distance_emulator() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class TrackingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def stop(self) -> None:
            events.append("emulator.stop")
            assert self.is_running is True
            assert self.distance_mm == 1500
            super().stop()

    class TrackingRelayAdapter(FakeRelayAdapter):
        def all_off(self) -> None:
            events.append("relay.all_off")
            super().all_off()

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def close(self) -> None:
            events.append("camera.close")
            super().close()

    uart = TrackingSerialAdapter()
    emulator = TrackingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    with pytest.raises(
        RuntimeError,
        match="HIL test execution failed",
    ):
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ) as session:
            assert uart.is_open is True
            assert camera.is_open is True
            assert emulator.is_running is True

            assert session.distance_emulator is not None
            session.distance_emulator.set_distance(1500)

            session.relay.set_channel(1, True)
            session.relay.set_channel(3, True)

            assert emulator.distance_mm == 1500
            assert relay.get_channel(1) is True
            assert relay.get_channel(3) is True
            assert events == []

            raise RuntimeError("HIL test execution failed")

    assert events == [
        "camera.close",
        "relay.all_off",
        "relay.close",
        "emulator.stop",
        "uart.close",
    ]

    assert uart.is_open is False
    assert camera.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None

    for channel in range(1, 5):
        assert relay.get_channel(channel) is False

def test_hil_session_emulator_stop_failure() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class FailingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def stop(self) -> None:
            events.append("emulator.stop")
            raise RuntimeError("Emulator stop failed")

    class TrackingRelayAdapter(FakeRelayAdapter):
        def all_off(self) -> None:
            events.append("relay.all_off")
            super().all_off()

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def close(self) -> None:
            events.append("camera.close")
            super().close()

    uart = TrackingSerialAdapter()
    emulator = FailingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    with pytest.raises(
        ExceptionGroup,
        match="HIL execution failed",
    ) as exc_info:
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ) as session:
            assert emulator.is_running is True

            assert session.distance_emulator is not None
            session.distance_emulator.set_distance(2000)
            session.relay.set_channel(1, True)

            assert emulator.distance_mm == 2000
            assert relay.get_channel(1) is True
            assert events == []

    assert events == [
        "camera.close",
        "relay.all_off",
        "relay.close",
        "emulator.stop",
        "uart.close",
    ]

    errors = exc_info.value.exceptions

    assert len(errors) == 1
    assert isinstance(errors[0], RuntimeError)
    assert str(errors[0]) == "Emulator stop failed"

    assert uart.is_open is False
    assert camera.is_open is False

    assert emulator.is_running is True
    assert emulator.distance_mm == 2000

    for channel in range(1, 5):
        assert relay.get_channel(channel) is False

def test_hil_session_emulator_cleanup_after_relay_failure() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class TrackingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def stop(self) -> None:
            events.append("emulator.stop")
            assert self.is_running is True
            assert self.distance_mm == 1200
            super().stop()

    class FailingRelayAdapter(FakeRelayAdapter):
        def all_off(self) -> None:
            events.append("relay.all_off")
            raise RuntimeError("Relay all_off failed")

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def close(self) -> None:
            events.append("camera.close")
            super().close()

    uart = TrackingSerialAdapter()
    emulator = TrackingDistanceEmulatorAdapter()
    relay = FailingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    with pytest.raises(
        ExceptionGroup,
        match="HIL execution failed",
    ) as exc_info:
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ) as session:
            assert emulator.is_running is True

            assert session.distance_emulator is not None
            session.distance_emulator.set_distance(1200)

            session.relay.set_channel(1, True)

            assert emulator.distance_mm == 1200
            assert relay.get_channel(1) is True
            assert events == []

    assert events == [
        "camera.close",
        "relay.all_off",
        "relay.close",
        "emulator.stop",
        "uart.close",
    ]

    errors = exc_info.value.exceptions

    assert len(errors) == 1
    assert isinstance(errors[0], RuntimeError)
    assert str(errors[0]) == "Relay all_off failed"

    assert uart.is_open is False
    assert camera.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None

def test_hil_session_multiple_cleanup_failures_with_emulator() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class FailingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def stop(self) -> None:
            events.append("emulator.stop")
            raise RuntimeError("Emulator stop failed")

    class TrackingRelayAdapter(FakeRelayAdapter):
        def all_off(self) -> None:
            events.append("relay.all_off")
            super().all_off()

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class FailingCameraAdapter(FakeCameraAdapter):
        def close(self) -> None:
            events.append("camera.close")
            raise RuntimeError("Camera close failed")

    uart = TrackingSerialAdapter()
    emulator = FailingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = FailingCameraAdapter(frame)

    with pytest.raises(
        ExceptionGroup,
        match="HIL execution failed",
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

            assert session.distance_emulator is not None
            session.distance_emulator.set_distance(1800)

            session.relay.set_channel(1, True)
            session.relay.set_channel(4, True)

            assert emulator.distance_mm == 1800
            assert relay.get_channel(1) is True
            assert relay.get_channel(4) is True
            assert events == []

    assert events == [
        "camera.close",
        "relay.all_off",
        "relay.close",
        "emulator.stop",
        "uart.close",
    ]

    errors = exc_info.value.exceptions

    assert len(errors) == 2

    assert isinstance(errors[0], RuntimeError)
    assert str(errors[0]) == "Camera close failed"

    assert isinstance(errors[1], RuntimeError)
    assert str(errors[1]) == "Emulator stop failed"

    assert uart.is_open is False
    assert camera.is_open is True
    assert emulator.is_running is True
    assert emulator.distance_mm == 1800

    for channel in range(1, 5):
        assert relay.get_channel(channel) is False

def test_hil_session_primary_exception_and_emulator_stop_failure() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class FailingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def stop(self) -> None:
            events.append("emulator.stop")
            raise RuntimeError("Emulator stop failed")

    class TrackingRelayAdapter(FakeRelayAdapter):
        def all_off(self) -> None:
            events.append("relay.all_off")
            super().all_off()

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def close(self) -> None:
            events.append("camera.close")
            super().close()

    uart = TrackingSerialAdapter()
    emulator = FailingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    primary_error = ValueError("HIL test execution failed")

    with pytest.raises(
        ExceptionGroup,
        match="HIL execution failed",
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

            assert session.distance_emulator is not None
            session.distance_emulator.set_distance(2500)

            session.relay.set_channel(2, True)

            assert emulator.distance_mm == 2500
            assert relay.get_channel(2) is True
            assert events == []

            raise primary_error

    assert events == [
        "camera.close",
        "relay.all_off",
        "relay.close",
        "emulator.stop",
        "uart.close",
    ]

    errors = exc_info.value.exceptions

    assert len(errors) == 2

    assert errors[0] is primary_error
    assert isinstance(errors[0], ValueError)
    assert str(errors[0]) == "HIL test execution failed"

    assert isinstance(errors[1], RuntimeError)
    assert str(errors[1]) == "Emulator stop failed"

    assert uart.is_open is False
    assert camera.is_open is False
    assert emulator.is_running is True
    assert emulator.distance_mm == 2500

    for channel in range(1, 5):
        assert relay.get_channel(channel) is False

def test_hil_session_cannot_be_reused_after_emulator_failure() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def open(self) -> None:
            events.append("uart.open")
            super().open()

        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class FailingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def start(self) -> None:
            events.append("emulator.start")
            super().start()
            self.set_distance(1000)
            raise RuntimeError("Emulator initialization failed")

        def stop(self) -> None:
            events.append("emulator.stop")
            super().stop()

    class TrackingRelayAdapter(FakeRelayAdapter):
        def open(self) -> None:
            events.append("relay.open")
            super().open()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def open(self) -> None:
            events.append("camera.open")
            super().open()

    uart = TrackingSerialAdapter()
    emulator = FailingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    session = HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
        distance_emulator=emulator,
    )

    with pytest.raises(
        RuntimeError,
        match="Emulator initialization failed",
    ):
        with session:
            pytest.fail("HIL session should not start")

    expected_events = [
        "uart.open",
        "emulator.start",
        "emulator.stop",
        "uart.close",
    ]

    assert events == expected_events
    assert uart.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None
    assert camera.is_open is False

    with pytest.raises(
        RuntimeError,
        match="HILSession cannot be reused",
    ):
        with session:
            pytest.fail("HIL session should not be reused")

    assert events == expected_events
    assert uart.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None
    assert camera.is_open is False

def test_hil_session_keyboard_interrupt_during_initialization() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def open(self) -> None:
            events.append("uart.open")
            super().open()

        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class InterruptingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def start(self) -> None:
            events.append("emulator.start")
            super().start()
            self.set_distance(1000)
            raise KeyboardInterrupt("Initialization interrupted")

        def stop(self) -> None:
            events.append("emulator.stop")
            assert self.is_running is True
            assert self.distance_mm == 1000
            super().stop()

    class TrackingRelayAdapter(FakeRelayAdapter):
        def open(self) -> None:
            events.append("relay.open")
            super().open()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def open(self) -> None:
            events.append("camera.open")
            super().open()

    uart = TrackingSerialAdapter()
    emulator = InterruptingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    with pytest.raises(
        KeyboardInterrupt,
        match="Initialization interrupted",
    ):
        with HILSession(
            uart=uart,
            relay=relay,
            camera=camera,
            distance_emulator=emulator,
        ):
            pytest.fail("HIL session should not start")

    assert events == [
        "uart.open",
        "emulator.start",
        "emulator.stop",
        "uart.close",
    ]

    assert uart.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None
    assert camera.is_open is False

def test_hil_session_keyboard_interrupt_during_runtime() -> None:
    events: list[str] = []

    class TrackingSerialAdapter(FakeSerialAdapter):
        def close(self) -> None:
            events.append("uart.close")
            super().close()

    class TrackingDistanceEmulatorAdapter(FakeDistanceEmulatorAdapter):
        def stop(self) -> None:
            events.append("emulator.stop")
            assert self.is_running is True
            assert self.distance_mm == 1600
            super().stop()

    class TrackingRelayAdapter(FakeRelayAdapter):
        def all_off(self) -> None:
            events.append("relay.all_off")
            super().all_off()

        def close(self) -> None:
            events.append("relay.close")
            super().close()

    class TrackingCameraAdapter(FakeCameraAdapter):
        def close(self) -> None:
            events.append("camera.close")
            super().close()

    uart = TrackingSerialAdapter()
    emulator = TrackingDistanceEmulatorAdapter()
    relay = TrackingRelayAdapter(channels=4)

    frame = Frame(
        data=b"",
        timestamp=0.0,
        width=1,
        height=1,
        encoding="RGB",
    )
    camera = TrackingCameraAdapter(frame)

    interrupt = KeyboardInterrupt("HIL execution interrupted")

    with pytest.raises(
        KeyboardInterrupt,
        match="HIL execution interrupted",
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

            assert session.distance_emulator is not None
            session.distance_emulator.set_distance(1600)

            session.relay.set_channel(2, True)
            session.relay.set_channel(4, True)

            assert emulator.distance_mm == 1600
            assert relay.get_channel(2) is True
            assert relay.get_channel(4) is True
            assert events == []

            raise interrupt

    assert exc_info.value is interrupt

    assert events == [
        "camera.close",
        "relay.all_off",
        "relay.close",
        "emulator.stop",
        "uart.close",
    ]

    assert uart.is_open is False
    assert camera.is_open is False
    assert emulator.is_running is False
    assert emulator.distance_mm is None

    for channel in range(1, 5):
        assert relay.get_channel(channel) is False
