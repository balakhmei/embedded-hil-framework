"""Physical smoke test for the Raspberry Pi 5 HIL bench."""

from pathlib import Path

import pytest

from embedded_hil.config.factory import create_hardware_adapters
from embedded_hil.config.loader import load_yaml_config
from embedded_hil.core.hil_session import HILSession
from embedded_hil.adapters.real.serial import RealSerialAdapter
from embedded_hil.adapters.real.relay import RealRelayAdapter
from embedded_hil.adapters.real.camera import RealCameraAdapter


@pytest.mark.hil
def test_real_hil_session_smoke() -> None:
    """Verify UART, relay and camera lifecycle on real hardware."""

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

    with HILSession(
        uart=uart,
        relay=relay,
        camera=camera,
    ):
        assert uart._serial is not None
        assert relay._serial is not None
        assert camera._is_open is True

    assert uart._serial is None or not uart._serial.is_open
    assert relay._serial is None or not relay._serial.is_open
    assert camera._is_open is False
