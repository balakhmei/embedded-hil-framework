"""Unit tests for Camera Adapter Factory."""

import pytest

from embedded_hil.adapters.real.camera import RealCameraAdapter
from embedded_hil.config.factory import create_camera_adapter


def test_camera_factory_creates_adapter() -> None:
    """Factory creates an adapter with configured parameters."""
    config = {
        "driver": "picamera2",
        "width": 1280,
        "height": 720,
        "camera_index": 0,
    }

    camera = create_camera_adapter(config)

    assert isinstance(camera, RealCameraAdapter)
    assert camera.width == 1280
    assert camera.height == 720
    assert camera.camera_index == 0
    assert camera._is_open is False
    assert camera._camera is None


def test_camera_factory_uses_defaults() -> None:
    """Factory applies default camera settings."""
    camera = create_camera_adapter({"driver": "picamera2"})

    assert camera.width == 640
    assert camera.height == 480
    assert camera.camera_index == 0


@pytest.mark.parametrize(
    "config",
    [
        {"driver": "unsupported"},
        {"driver": "picamera2", "width": 0},
        {"driver": "picamera2", "width": -1},
        {"driver": "picamera2", "width": True},
        {"driver": "picamera2", "height": 0},
        {"driver": "picamera2", "height": "480"},
        {"driver": "picamera2", "camera_index": -1},
        {"driver": "picamera2", "camera_index": True},
    ],
)
def test_camera_factory_rejects_invalid_config(
    config: dict,
) -> None:
    """Factory rejects unsupported or invalid settings."""
    with pytest.raises(ValueError):
        create_camera_adapter(config)
