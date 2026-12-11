from embedded_hil.interfaces.sensor_emulator import SensorEmulatorPort
from embedded_hil.interfaces.distance_emulator import DistanceEmulatorPort
from embedded_hil.adapters.fake.distance_emulator import (
    FakeDistanceEmulatorAdapter,
)
from embedded_hil.adapters.real.distance_emulator import (
    RealDistanceEmulatorAdapter,
)
from embedded_hil.adapters.real.pico_usb_client import PicoUsbClient


def create_sensor_emulator() -> SensorEmulatorPort:
    return FakeDistanceEmulatorAdapter()


def create_distance_emulator() -> DistanceEmulatorPort:
    return FakeDistanceEmulatorAdapter()


def create_real_sensor_emulator(
    client: PicoUsbClient,
) -> SensorEmulatorPort:
    return RealDistanceEmulatorAdapter(client)


def create_real_distance_emulator(
    client: PicoUsbClient,
) -> DistanceEmulatorPort:
    return RealDistanceEmulatorAdapter(client)