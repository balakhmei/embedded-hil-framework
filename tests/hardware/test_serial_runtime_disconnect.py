
import os

import pytest
import serial

from embedded_hil.adapters.real.serial import RealSerialAdapter


@pytest.mark.hil
def test_serial_runtime_disconnect() -> None:
    """Validate manual recovery after physical USB disconnection."""

    if os.getenv("HIL_RUNTIME_DISCONNECT") != "1":
        pytest.skip("Interactive USB disconnect test is disabled")

    port = os.getenv("HIL_SERIAL_PORT")
    if not port:
        pytest.skip("HIL_SERIAL_PORT is not configured")

    adapter = RealSerialAdapter(
        port=port,
        baudrate=115200,
        timeout=1.0,
    )

    def check_loopback(payload: bytes) -> None:
        adapter.write(payload)
        received = adapter.read(len(payload))
        assert received == payload

    try:
        # Phase 1: verify communication before disconnection.
        adapter.open()
        check_loopback(b"BEFORE_DISCONNECT")
        print("\nInitial UART loopback: PASS")

        # Phase 2: disconnect while the port remains open.
        input(
            "\nPhysically disconnect FT232R USB, "
            "then press Enter..."
        )

        with pytest.raises(
            (serial.SerialException, OSError)
        ):
            adapter.write(b"DISCONNECTED")

        print("USB disconnect detected: PASS")

        # Phase 3: reconnect and recover explicitly.
        input(
            "\nReconnect FT232R USB, wait for enumeration, "
            "then press Enter..."
        )

        adapter.close()
        adapter.open()

        check_loopback(b"AFTER_RECONNECT")
        print("UART recovery after reconnect: PASS")

    finally:
        adapter.close()
