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
    assert camera.autofocus is False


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


@pytest.mark.parametrize("autofocus", [True, False])
def test_camera_factory_passes_autofocus(
    autofocus: bool,
) -> None:
    """Factory passes autofocus setting to camera adapter."""
    config = {
        "driver": "picamera2",
        "width": 640,
        "height": 480,
        "camera_index": 0,
        "autofocus": autofocus,
    }

    camera = create_camera_adapter(config)

    assert isinstance(camera, RealCameraAdapter)
    assert camera.autofocus is autofocus
    assert camera._is_open is False


@pytest.mark.parametrize(
    "autofocus",
    [None, 0, 1, "true", "false", [], {}],
)
def test_camera_factory_rejects_invalid_autofocus(
    autofocus: object,
) -> None:
    """Factory rejects non-boolean autofocus values."""
    config = {
        "driver": "picamera2",
        "autofocus": autofocus,
    }

    with pytest.raises(
        ValueError,
        match="Camera autofocus must be a boolean",
    ):
        create_camera_adapter(config)
