"""Camera adapter for Raspberry Pi Camera Module 3."""

import time
from typing import Any

from embedded_hil.core.frame import Frame


class RealCameraAdapter:
    """Real camera adapter using Picamera2."""

    def __init__(
        self,
        width: int = 640,
        height: int = 480,
        camera_index: int = 0,
        backend: Any = None,
        backend_factory: Any = None,
        autofocus: bool = False,
    ) -> None:
        self.width = width
        self.height = height
        self.camera_index = camera_index
        self.autofocus = autofocus

        self._camera = backend
        self._backend_factory = backend_factory
        self._is_open = False


    def open(self) -> None:
        if self._is_open:
            raise RuntimeError("Camera is already open")

        camera = self._camera

        if camera is None:
            if self._backend_factory is not None:
                camera = self._backend_factory()
            else:
                from picamera2 import Picamera2  # type: ignore[import-not-found,import-untyped]

                camera = Picamera2(self.camera_index)

        try:
            config = camera.create_still_configuration(
                main={
                    "size": (self.width, self.height),
                    "format": "RGB888",
                }
            )
            camera.configure(config)
            camera.start()

            if self.autofocus:
                success = camera.autofocus_cycle()
                if not success:
                    raise RuntimeError("Camera autofocus failed")

        except Exception:
            try:
                camera.close()
            finally:
                self._camera = None
                self._is_open = False
            raise

        self._camera = camera
        self._is_open = True


    def capture(self) -> Frame:
        if not self._is_open or self._camera is None:
            raise RuntimeError("Camera is closed")

        image = self._camera.capture_array()

        # Picamera2 RGB888 arrays use BGR byte ordering.
        rgb_image = image[:, :, ::-1]

        return Frame(
            data=rgb_image.tobytes(),
            timestamp=time.time(),
            width=self.width,
            height=self.height,
            encoding="rgb888",
        )


    def close(self) -> None:
        if not self._is_open:
            return

        camera = self._camera

        try:
            if camera is not None:
                try:
                    camera.stop()
                finally:
                    camera.close()
        finally:
            self._camera = None
            self._is_open = False
