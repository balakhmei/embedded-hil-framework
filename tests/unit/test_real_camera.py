"""Unit tests for RealCameraAdapter."""

import pytest

from embedded_hil.adapters.real.camera import RealCameraAdapter


def test_capture_when_camera_closed() -> None:
    """Capture must fail before opening the camera."""
    camera = RealCameraAdapter()

    with pytest.raises(RuntimeError, match="Camera is closed"):
        camera.capture()


def test_camera_open_capture_close() -> None:
    """Validate the complete camera lifecycle with a fake backend."""
    from unittest.mock import MagicMock

    import numpy as np

    backend = MagicMock()

    # One pixel in BGR order: blue=10, green=20, red=30.
    backend.capture_array.return_value = np.array(
        [[[10, 20, 30]]],
        dtype=np.uint8,
    )

    camera = RealCameraAdapter(
        width=1,
        height=1,
        backend=backend,
    )

    camera.open()
    frame = camera.capture()
    camera.close()

    backend.configure.assert_called_once()
    backend.start.assert_called_once()
    backend.capture_array.assert_called_once()
    backend.stop.assert_called_once()
    backend.close.assert_called_once()

    assert frame.width == 1
    assert frame.height == 1
    assert frame.encoding == "rgb888"
    assert frame.data == bytes([30, 20, 10])
    assert frame.timestamp > 0


def test_camera_rejects_double_open() -> None:
    """Opening an already opened camera must raise RuntimeError."""
    from unittest.mock import MagicMock

    backend = MagicMock()
    camera = RealCameraAdapter(backend=backend)

    try:
        camera.open()

        with pytest.raises(
            RuntimeError,
            match="Camera is already open",
        ):
            camera.open()

        backend.start.assert_called_once()
    finally:
        camera.close()


def test_camera_start_failure_cleans_up() -> None:
    """Failed camera startup must release resources."""
    from unittest.mock import MagicMock

    backend = MagicMock()
    backend.start.side_effect = RuntimeError("Camera start failed")

    camera = RealCameraAdapter(backend=backend)

    with pytest.raises(
        RuntimeError,
        match="Camera start failed",
    ):
        camera.open()

    backend.configure.assert_called_once()
    backend.start.assert_called_once()
    backend.close.assert_called_once()

    assert camera._camera is None
    assert camera._is_open is False

    with pytest.raises(
        RuntimeError,
        match="Camera is closed",
    ):
        camera.capture()


def test_camera_stop_failure_still_closes_backend() -> None:
    """Backend must be closed even if stopping capture fails."""
    from unittest.mock import MagicMock

    backend = MagicMock()
    backend.stop.side_effect = RuntimeError("Camera stop failed")

    camera = RealCameraAdapter(backend=backend)
    camera.open()

    with pytest.raises(
        RuntimeError,
        match="Camera stop failed",
    ):
        camera.close()

    backend.stop.assert_called_once()
    backend.close.assert_called_once()

    assert camera._camera is None
    assert camera._is_open is False


def test_camera_can_reopen_with_injected_backend() -> None:
    """Each open cycle must use a fresh backend."""
    from unittest.mock import MagicMock

    backend1 = MagicMock()
    backend2 = MagicMock()

    factory = MagicMock(side_effect=[backend1, backend2])

    camera = RealCameraAdapter(backend_factory=factory)

    camera.open()
    camera.close()

    camera.open()
    camera.close()

    assert factory.call_count == 2

    for backend in (backend1, backend2):
        backend.configure.assert_called_once()
        backend.start.assert_called_once()
        backend.stop.assert_called_once()
        backend.close.assert_called_once()

    assert camera._camera is None
    assert camera._is_open is False


def test_camera_autofocus_success() -> None:
    """Autofocus must run once when enabled."""
    from unittest.mock import MagicMock

    backend = MagicMock()
    backend.autofocus_cycle.return_value = True

    camera = RealCameraAdapter(
        backend=backend,
        autofocus=True,
    )

    try:
        camera.open()

        backend.start.assert_called_once()
        backend.autofocus_cycle.assert_called_once()
        assert camera._is_open is True
    finally:
        camera.close()

    backend.stop.assert_called_once()
    backend.close.assert_called_once()


def test_camera_autofocus_failure_cleans_up() -> None:
    """Failed autofocus must release camera resources."""
    from unittest.mock import MagicMock

    backend = MagicMock()
    backend.autofocus_cycle.return_value = False

    camera = RealCameraAdapter(
        backend=backend,
        autofocus=True,
    )

    with pytest.raises(
        RuntimeError,
        match="Camera autofocus failed",
    ):
        camera.open()

    backend.start.assert_called_once()
    backend.autofocus_cycle.assert_called_once()
    backend.close.assert_called_once()

    assert camera._camera is None
    assert camera._is_open is False
