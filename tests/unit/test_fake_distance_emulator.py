import pytest

from embedded_hil.adapters.fake.distance_emulator import (
    FakeDistanceEmulatorAdapter,
)


def test_emulator_lifecycle():
    emulator = FakeDistanceEmulatorAdapter()

    assert emulator.is_running is False
    assert emulator.distance_mm is None

    emulator.start()
    assert emulator.is_running is True
    assert emulator.distance_mm is None

    emulator.set_distance(1200)
    assert emulator.distance_mm == 1200

    emulator.reset()
    assert emulator.is_running is True
    assert emulator.distance_mm is None

    emulator.set_distance(500)
    emulator.stop()
    assert emulator.is_running is False
    assert emulator.distance_mm is None


def test_set_distance_when_stopped():
    emulator = FakeDistanceEmulatorAdapter()

    with pytest.raises(RuntimeError, match="Emulator is not running"):
        emulator.set_distance(1000)


@pytest.mark.parametrize("distance_mm", [-100, 0, 19, 4001])
def test_invalid_distance(distance_mm):
    emulator = FakeDistanceEmulatorAdapter()
    emulator.start()

    with pytest.raises(ValueError):
        emulator.set_distance(distance_mm)

    assert emulator.distance_mm is None


@pytest.mark.parametrize("distance_mm", [20, 4000])
def test_valid_distance_boundaries(distance_mm):
    emulator = FakeDistanceEmulatorAdapter()
    emulator.start()

    emulator.set_distance(distance_mm)

    assert emulator.distance_mm == distance_mm


@pytest.mark.parametrize("distance_mm", [True, 100.5, "100"])
def test_invalid_distance_type(distance_mm):
    emulator = FakeDistanceEmulatorAdapter()
    emulator.start()

    with pytest.raises(ValueError):
        emulator.set_distance(distance_mm)

    assert emulator.distance_mm is None
