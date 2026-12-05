"""Physical USB disconnect test during an active HILSession."""

import os
from pathlib import Path

import pytest
import serial

from embedded_hil.config.factory import create_hardware_adapters
from embedded_hil.config.loader import load_yaml_config
from embedded_hil.core.hil_session import HILSession
from embedded_hil.adapters.real.serial import RealSerialAdapter
from embedded_hil.adapters.real.relay import RealRelayAdapter
from embedded_hil.adapters.real.camera import RealCameraAdapter


@pytest.mark.hil
def test_hil_session_runtime_uart_disconnect() -> None:
    """Verify HILSession cleanup after physical UART disconnection."""

    if os.getenv("HIL_RUNTIME_DISCONNECT") != "1":
        pytest.skip("Interactive USB disconnect test is disabled")

    config = load_yaml_config(
        Path("configs/bench.rpi5.example.yaml")
    )
    adapters = create_hardware_adapters(config["hardware"])

    uart = adapters["uart"]
    relay = adapters["relay"]
    camera = adapters["camera"]

    assert isinstance(uart, RealSerialAdapter)
    assert isinstance(relay, RealRelayAdapter)
    assert isinstance(camera, RealCameraAdapter)

    disconnect_attempted = False
    uart_failure_detected = False

    with pytest.raises((serial.SerialException, OSError)):
        with HILSession(uart=uart, relay=relay, camera=camera):
            payload = b"BEFORE_DISCONNECT"
            uart.write(payload)
            assert uart.read(len(payload)) == payload

            frame = camera.capture()
            assert frame.width == 640
            assert frame.height == 480

            relay.set_channel(1, True)
            relay.set_channel(1, False)

            input(
                "\nDisconnect FT232R USB only, "
                "then press Enter..."
            )

            disconnect_attempted = True
            try:
                uart.write(b"AFTER_DISCONNECT")
            except (serial.SerialException, OSError):
                uart_failure_detected = True
                raise

    assert disconnect_attempted, (
        "UART exception occurred before the disconnect test"
    )

    assert uart_failure_detected, (
        "Expected UART write failure was not detected"
    )

    assert uart._serial is None
    assert relay._serial is None
    assert camera._is_open is False

    print("\nHILSession cleanup after USB disconnect: PASS")
