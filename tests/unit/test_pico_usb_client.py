import pytest

from unittest.mock import MagicMock, call, patch

from embedded_hil.adapters.real.pico_usb_client import PicoUsbClient


def test_connect_configures_serial_port() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        client = PicoUsbClient(
            port="/dev/ttyACM0",
            baudrate=9600,
            timeout=2.0,
        )
        client.connect()

        try:
            mock_serial.assert_called_once_with(
                port="/dev/ttyACM0",
                baudrate=9600,
                timeout=2.0,
                write_timeout=2.0,
            )
        finally:
            client.close()


def test_connect_rejects_already_open_connection() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                RuntimeError,
                match="Pico USB connection is already open",
            ):
                client.connect()

            mock_serial.assert_called_once()
        finally:
            client.close()


def test_close_releases_serial_connection() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection: MagicMock = mock_serial.return_value

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        assert client._serial is connection

        client.close()

        connection.close.assert_called_once()
        assert client._serial is None


def test_close_is_idempotent() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        client.close()
        client.close()

        connection.close.assert_called_once()
        assert client._serial is None


def test_close_clears_connection_on_failure() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.close.side_effect = OSError("USB close failed")

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        with pytest.raises(OSError, match="USB close failed"):
            client.close()

        assert client._serial is None
        connection.close.assert_called_once()

        client.close()
        connection.close.assert_called_once()


def test_reconnect_after_close() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        first_connection: MagicMock = mock_serial.return_value
        second_connection: MagicMock = MagicMock()

        mock_serial.side_effect = [
            first_connection,
            second_connection,
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")

        client.connect()
        assert client._serial is first_connection

        client.close()
        assert client._serial is None

        client.connect()
        try:
            assert client._serial is second_connection
            assert mock_serial.call_count == 2

            first_connection.close.assert_called_once()
            second_connection.close.assert_not_called()
        finally:
            client.close()

        second_connection.close.assert_called_once()
        assert client._serial is None


@pytest.mark.parametrize(
    "command",
    [
        "get_version",
        "get_config",
        "set_distance",
        "set_no_echo",
    ],
)
def test_commands_require_connection(command: str) -> None:
    client = PicoUsbClient(port="/dev/ttyACM0")

    with pytest.raises(
        RuntimeError,
        match="Pico USB connection is not open",
    ):
        if command == "get_version":
            client.get_version()
        elif command == "get_config":
            client.get_config()
        elif command == "set_distance":
            client.set_distance(1000)
        elif command == "set_no_echo":
            client.set_no_echo()
        else:
            pytest.fail(f"Unknown command: {command}")

    assert client._serial is None
    assert client._next_request_id == 1


def test_get_version() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        mock_serial.return_value.write.return_value = len(b"1 VERSION\n")
        mock_serial.return_value.readline.return_value = (
            b"1 OK VERSION 0.1.0 PROTOCOL 1\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        version = client.get_version()

        assert version == ("0.1.0", 1)
        mock_serial.return_value.write.assert_called_once_with(
            b"1 VERSION\n"
        )

        client.close()
        mock_serial.return_value.close.assert_called_once()


def test_get_version_rejects_wrong_request_id() -> None:
    import pytest

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        mock_serial.return_value.write.return_value = len(b"1 VERSION\n")
        mock_serial.return_value.readline.return_value = (
            b"2 OK VERSION 0.1.0 PROTOCOL 1\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                ValueError,
                match="Invalid Pico VERSION response",
            ):
                client.get_version()
        finally:
            client.close()


def test_get_version_increments_request_id() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = [
            len(b"1 VERSION\n"),
            len(b"2 VERSION\n"),
        ]
        connection.readline.side_effect = [
            b"1 OK VERSION 0.1.0 PROTOCOL 1\n",
            b"2 OK VERSION 0.1.0 PROTOCOL 1\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            assert client.get_version() == ("0.1.0", 1)
            assert client.get_version() == ("0.1.0", 1)

            assert connection.write.call_args_list == [
                ( (b"1 VERSION\n",), ),
                ( (b"2 VERSION\n",), ),
            ]
        finally:
            client.close()


def test_get_version_timeout_does_not_reuse_request_id() -> None:
    import pytest
    from unittest.mock import call

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = [
            len(b"1 VERSION\n"),
            len(b"2 VERSION\n"),
        ]
        connection.readline.side_effect = [
            b"",
            b"2 OK VERSION 0.1.0 PROTOCOL 1\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(TimeoutError):
                client.get_version()

            assert client.get_version() == ("0.1.0", 1)

            assert connection.write.call_args_list == [
                call(b"1 VERSION\n"),
                call(b"2 VERSION\n"),
            ]
        finally:
            client.close()


def test_get_version_skips_stale_response() -> None:
    from unittest.mock import call

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = [
            len(b"1 VERSION\n"),
            len(b"2 VERSION\n"),
        ]
        connection.readline.side_effect = [
            b"",
            b"1 OK VERSION 0.1.0 PROTOCOL 1\n",
            b"2 OK VERSION 0.1.0 PROTOCOL 1\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(TimeoutError):
                client.get_version()

            assert client.get_version() == ("0.1.0", 1)

            assert connection.write.call_args_list == [
                call(b"1 VERSION\n"),
                call(b"2 VERSION\n"),
            ]
        finally:
            client.close()


def test_get_version_stale_responses_respect_deadline() -> None:
    from unittest.mock import patch as mock_patch

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = [
            len(b"1 VERSION\n"),
            len(b"2 VERSION\n"),
        ]
        connection.readline.side_effect = [
            b"1 OK VERSION 0.1.0 PROTOCOL 1\n",
            b"1 OK VERSION 0.1.0 PROTOCOL 1\n",
            b"1 OK VERSION 0.1.0 PROTOCOL 1\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0", timeout=1.0)
        client.connect()

        with mock_patch(
            "embedded_hil.adapters.real.pico_usb_client.time.monotonic",
            side_effect=[0.0, 0.2, 0.6, 1.1],
            create=True,
        ):
            try:
                client._next_request_id = 2

                with pytest.raises(
                    TimeoutError,
                    match="Pico VERSION response timeout",
                ):
                    client.get_version()
            finally:
                client.close()


def test_get_version_limits_read_timeout_to_remaining_deadline() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 VERSION\n")
        connection.readline.return_value = (
            b"1 OK VERSION 0.1.0 PROTOCOL 1\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0", timeout=1.0)
        client.connect()

        with patch(
            "embedded_hil.adapters.real.pico_usb_client.time.monotonic",
            side_effect=[0.0, 0.75],
        ):
            try:
                assert client.get_version() == ("0.1.0", 1)
                assert connection.timeout == pytest.approx(0.25)
            finally:
                client.close()


def test_get_config_no_echo() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 GET\n")
        connection.readline.return_value = b"1 OK GET NO_ECHO\n"

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            config = client.get_config()

            assert config == ("NO_ECHO", None)
            connection.write.assert_called_once_with(b"1 GET\n")
        finally:
            client.close()


def test_get_config_distance() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 GET\n")
        connection.readline.return_value = (
            b"1 OK GET DISTANCE 1000\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            config = client.get_config()

            assert config == ("DISTANCE", 1000)
            connection.write.assert_called_once_with(b"1 GET\n")
        finally:
            client.close()


@pytest.mark.parametrize("distance_mm", [19, 4001])
def test_get_config_rejects_out_of_range_distance(
    distance_mm: int,
) -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 GET\n")
        connection.readline.return_value = (
            f"1 OK GET DISTANCE {distance_mm}\n".encode("ascii")
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                ValueError, match="Pico GET distance out of range"
            ):
                client.get_config()
        finally:
            client.close()


def test_get_config_rejects_non_numeric_distance() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 GET\n")
        connection.readline.return_value = (
            b"1 OK GET DISTANCE abc\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                ValueError, match="Invalid Pico GET distance"
            ):
                client.get_config()
        finally:
            client.close()


def test_get_config_rejects_wrong_request_id() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 GET\n")
        connection.readline.return_value = (
            b"2 OK GET DISTANCE 1000\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                ValueError, match="Invalid Pico GET response"
            ):
                client.get_config()
        finally:
            client.close()


def test_get_config_skips_stale_response() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"2 GET\n")
        connection.readline.side_effect = [
            b"1 OK GET DISTANCE 500\n",
            b"2 OK GET DISTANCE 1000\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()
        client._next_request_id = 2

        try:
            assert client.get_config() == ("DISTANCE", 1000)
            connection.write.assert_called_once_with(b"2 GET\n")
            assert connection.readline.call_count == 2
        finally:
            client.close()


def test_get_config_timeout_does_not_reuse_request_id() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = [
            len(b"1 GET\n"),
            len(b"2 GET\n"),
        ]
        connection.readline.side_effect = [
            b"",
            b"2 OK GET DISTANCE 1000\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                TimeoutError, match="Pico GET response timeout"
            ):
                client.get_config()

            assert client.get_config() == ("DISTANCE", 1000)

            assert connection.write.call_args_list == [
                call(b"1 GET\n"),
                call(b"2 GET\n"),
            ]
        finally:
            client.close()


def test_get_config_stale_responses_respect_deadline() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"2 GET\n")
        connection.readline.side_effect = [
            b"1 OK GET DISTANCE 500\n",
            b"1 OK GET DISTANCE 500\n",
            b"1 OK GET DISTANCE 500\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0", timeout=1.0)
        client.connect()

        with patch(
            "embedded_hil.adapters.real.pico_usb_client.time.monotonic",
            side_effect=[0.0, 0.2, 0.6, 1.1],
        ):
            try:
                client._next_request_id = 2

                with pytest.raises(
                    TimeoutError,
                    match="Pico GET response timeout",
                ):
                    client.get_config()

                connection.write.assert_called_once_with(b"2 GET\n")
                assert connection.readline.call_count == 2
            finally:
                client.close()


def test_get_config_limits_read_timeout_to_remaining_deadline() -> None:
    with (
        patch(
            "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
        ) as mock_serial,
        patch(
            "embedded_hil.adapters.real.pico_usb_client.time.monotonic",
            side_effect=[0.0, 0.75],
        ),
    ):
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 GET\n")
        connection.readline.return_value = b"1 OK GET NO_ECHO\n"

        client = PicoUsbClient(
            port="/dev/ttyACM0",
            timeout=1.0,
        )
        client.connect()

        try:
            assert client.get_config() == ("NO_ECHO", None)
            assert connection.timeout == pytest.approx(0.25)
        finally:
            client.close()


def test_set_distance() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 DISTANCE 1000\n")
        connection.readline.return_value = b"1 OK DISTANCE 1000\n"

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            client.set_distance(1000)

            connection.write.assert_called_once_with(
                b"1 DISTANCE 1000\n"
            )
        finally:
            client.close()


@pytest.mark.parametrize(
    "distance_mm",
    [19, 4001, -1, 0, True, 100.5, "1000"],
)
def test_set_distance_rejects_invalid_values(
    distance_mm: object,
) -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                ValueError,
                match="Pico distance must be 20..4000 mm",
            ):
                client.set_distance(distance_mm)  # type: ignore[arg-type]

            connection.write.assert_not_called()
        finally:
            client.close()


@pytest.mark.parametrize("distance_mm", [20, 4000])
def test_set_distance_accepts_boundary_values(
    distance_mm: int,
) -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value

        command = f"1 DISTANCE {distance_mm}\n".encode("ascii")
        response = f"1 OK DISTANCE {distance_mm}\n".encode("ascii")

        connection.write.return_value = len(command)
        connection.readline.return_value = response

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            client.set_distance(distance_mm)
            connection.write.assert_called_once_with(command)
        finally:
            client.close()


def test_set_distance_rejects_wrong_acknowledgement() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 DISTANCE 1000\n")
        connection.readline.return_value = b"1 OK DISTANCE 500\n"

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                ValueError,
                match="Invalid Pico DISTANCE response",
            ):
                client.set_distance(1000)

            connection.write.assert_called_once_with(
                b"1 DISTANCE 1000\n"
            )
        finally:
            client.close()


def test_set_distance_rejects_wrong_request_id() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 DISTANCE 1000\n")
        connection.readline.return_value = b"2 OK DISTANCE 1000\n"

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                ValueError,
                match="Invalid Pico DISTANCE response",
            ):
                client.set_distance(1000)

            connection.write.assert_called_once_with(
                b"1 DISTANCE 1000\n"
            )
        finally:
            client.close()


def test_set_distance_skips_stale_response() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"2 DISTANCE 1000\n")
        connection.readline.side_effect = [
            b"1 OK DISTANCE 500\n",
            b"2 OK DISTANCE 1000\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()
        client._next_request_id = 2

        try:
            client.set_distance(1000)

            connection.write.assert_called_once_with(
                b"2 DISTANCE 1000\n"
            )
            assert connection.readline.call_count == 2
        finally:
            client.close()


def test_set_distance_timeout_does_not_reuse_request_id() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = [
            len(b"1 DISTANCE 500\n"),
            len(b"2 DISTANCE 1000\n"),
        ]
        connection.readline.side_effect = [
            b"",
            b"2 OK DISTANCE 1000\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                TimeoutError,
                match="Pico DISTANCE response timeout",
            ):
                client.set_distance(500)

            client.set_distance(1000)

            assert connection.write.call_args_list == [
                call(b"1 DISTANCE 500\n"),
                call(b"2 DISTANCE 1000\n"),
            ]
        finally:
            client.close()


def test_set_distance_stale_responses_respect_deadline() -> None:
    with (
        patch(
            "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
        ) as mock_serial,
        patch(
            "embedded_hil.adapters.real.pico_usb_client.time.monotonic",
            side_effect=[0.0, 0.2, 0.6, 1.1],
        ),
    ):
        connection = mock_serial.return_value
        connection.write.return_value = len(b"2 DISTANCE 1000\n")
        connection.readline.return_value = b"1 OK DISTANCE 500\n"

        client = PicoUsbClient(
            port="/dev/ttyACM0",
            timeout=1.0,
        )
        client.connect()
        client._next_request_id = 2

        try:
            with pytest.raises(
                TimeoutError,
                match="Pico DISTANCE response timeout",
            ):
                client.set_distance(1000)

            assert connection.readline.call_count == 2
        finally:
            client.close()


def test_set_distance_limits_read_timeout_to_remaining_deadline() -> None:
    with (
        patch(
            "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
        ) as mock_serial,
        patch(
            "embedded_hil.adapters.real.pico_usb_client.time.monotonic",
            side_effect=[0.0, 0.75],
        ),
    ):
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 DISTANCE 1000\n")
        connection.readline.return_value = b"1 OK DISTANCE 1000\n"

        client = PicoUsbClient(
            port="/dev/ttyACM0",
            timeout=1.0,
        )
        client.connect()

        try:
            client.set_distance(1000)
            assert connection.timeout == pytest.approx(0.25)
        finally:
            client.close()


def test_set_no_echo() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 NO_ECHO\n")
        connection.readline.return_value = b"1 OK NO_ECHO\n"

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            client.set_no_echo()

            connection.write.assert_called_once_with(
                b"1 NO_ECHO\n"
            )
        finally:
            client.close()


def test_set_no_echo_rejects_wrong_acknowledgement() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 NO_ECHO\n")
        connection.readline.return_value = b"1 OK DISTANCE 1000\n"

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                ValueError,
                match="Invalid Pico NO_ECHO response",
            ):
                client.set_no_echo()

            connection.write.assert_called_once_with(
                b"1 NO_ECHO\n"
            )
        finally:
            client.close()


def test_set_no_echo_rejects_wrong_request_id() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 NO_ECHO\n")
        connection.readline.return_value = b"2 OK NO_ECHO\n"

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                ValueError,
                match="Invalid Pico NO_ECHO response",
            ):
                client.set_no_echo()

            connection.write.assert_called_once_with(
                b"1 NO_ECHO\n"
            )
        finally:
            client.close()


def test_set_no_echo_skips_stale_response() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = len(b"2 NO_ECHO\n")
        connection.readline.side_effect = [
            b"1 OK NO_ECHO\n",
            b"2 OK NO_ECHO\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()
        client._next_request_id = 2

        try:
            client.set_no_echo()

            connection.write.assert_called_once_with(
                b"2 NO_ECHO\n"
            )
            assert connection.readline.call_count == 2
        finally:
            client.close()


def test_set_no_echo_timeout_does_not_reuse_request_id() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = [
            len(b"1 NO_ECHO\n"),
            len(b"2 NO_ECHO\n"),
        ]
        connection.readline.side_effect = [
            b"",
            b"2 OK NO_ECHO\n",
        ]

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                TimeoutError,
                match="Pico NO_ECHO response timeout",
            ):
                client.set_no_echo()

            client.set_no_echo()

            assert connection.write.call_args_list == [
                call(b"1 NO_ECHO\n"),
                call(b"2 NO_ECHO\n"),
            ]
        finally:
            client.close()


def test_set_no_echo_stale_responses_respect_deadline() -> None:
    with (
        patch(
            "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
        ) as mock_serial,
        patch(
            "embedded_hil.adapters.real.pico_usb_client.time.monotonic",
            side_effect=[0.0, 0.2, 0.6, 1.1],
        ),
    ):
        connection = mock_serial.return_value
        connection.write.return_value = len(b"2 NO_ECHO\n")
        connection.readline.return_value = b"1 OK NO_ECHO\n"

        client = PicoUsbClient(
            port="/dev/ttyACM0",
            timeout=1.0,
        )
        client.connect()
        client._next_request_id = 2

        try:
            with pytest.raises(
                TimeoutError,
                match="Pico NO_ECHO response timeout",
            ):
                client.set_no_echo()

            assert connection.readline.call_count == 2
        finally:
            client.close()


def test_set_no_echo_limits_read_timeout_to_remaining_deadline() -> None:
    with (
        patch(
            "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
        ) as mock_serial,
        patch(
            "embedded_hil.adapters.real.pico_usb_client.time.monotonic",
            side_effect=[0.0, 0.75],
        ),
    ):
        connection = mock_serial.return_value
        connection.write.return_value = len(b"1 NO_ECHO\n")
        connection.readline.return_value = b"1 OK NO_ECHO\n"

        client = PicoUsbClient(
            port="/dev/ttyACM0",
            timeout=1.0,
        )
        client.connect()

        try:
            client.set_no_echo()
            assert connection.timeout == pytest.approx(0.25)
        finally:
            client.close()


def test_get_version_rejects_partial_write() -> None:
    import serial

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = 3

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                serial.SerialTimeoutException,
                match="Incomplete Pico USB command write",
            ):
                client.get_version()

            connection.write.assert_called_once_with(
                b"1 VERSION\n"
            )
            connection.readline.assert_not_called()

            assert client._next_request_id == 2
        finally:
            client.close()


def test_get_config_rejects_partial_write() -> None:
    import serial

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = 3

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                serial.SerialTimeoutException,
                match="Incomplete Pico USB command write",
            ):
                client.get_config()

            connection.write.assert_called_once_with(
                b"1 GET\n"
            )
            connection.readline.assert_not_called()

            assert client._next_request_id == 2
        finally:
            client.close()


def test_set_distance_rejects_partial_write() -> None:
    import serial

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = 3

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                serial.SerialTimeoutException,
                match="Incomplete Pico USB command write",
            ):
                client.set_distance(1000)

            connection.write.assert_called_once_with(
                b"1 DISTANCE 1000\n"
            )
            connection.readline.assert_not_called()

            assert client._next_request_id == 2
        finally:
            client.close()


def test_set_no_echo_rejects_partial_write() -> None:
    import serial

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.return_value = 3

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                serial.SerialTimeoutException,
                match="Incomplete Pico USB command write",
            ):
                client.set_no_echo()

            connection.write.assert_called_once_with(
                b"1 NO_ECHO\n"
            )
            connection.readline.assert_not_called()

            assert client._next_request_id == 2
        finally:
            client.close()


def test_get_version_handles_write_timeout() -> None:
    import serial

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = (
            serial.SerialTimeoutException("Write timeout")
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                serial.SerialTimeoutException,
                match="Write timeout",
            ):
                client.get_version()

            connection.write.assert_called_once_with(
                b"1 VERSION\n"
            )
            connection.readline.assert_not_called()

            assert client._next_request_id == 2
        finally:
            client.close()


def test_get_config_handles_write_timeout() -> None:
    import serial

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = (
            serial.SerialTimeoutException("Write timeout")
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                serial.SerialTimeoutException,
                match="Write timeout",
            ):
                client.get_config()

            connection.write.assert_called_once_with(
                b"1 GET\n"
            )
            connection.readline.assert_not_called()

            assert client._next_request_id == 2
        finally:
            client.close()


def test_set_distance_handles_write_timeout() -> None:
    import serial

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = (
            serial.SerialTimeoutException("Write timeout")
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                serial.SerialTimeoutException,
                match="Write timeout",
            ):
                client.set_distance(1000)

            connection.write.assert_called_once_with(
                b"1 DISTANCE 1000\n"
            )
            connection.readline.assert_not_called()

            assert client._next_request_id == 2
        finally:
            client.close()


def test_set_no_echo_handles_write_timeout() -> None:
    import serial

    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value
        connection.write.side_effect = (
            serial.SerialTimeoutException("Write timeout")
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            with pytest.raises(
                serial.SerialTimeoutException,
                match="Write timeout",
            ):
                client.set_no_echo()

            connection.write.assert_called_once_with(
                b"1 NO_ECHO\n"
            )
            connection.readline.assert_not_called()

            assert client._next_request_id == 2
        finally:
            client.close()


def test_get_version_handles_request_id_exhaustion() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value

        command = b"65535 VERSION\n"

        connection.write.return_value = len(command)
        connection.readline.return_value = (
            b"65535 OK VERSION 1.0.0 PROTOCOL 1\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            client._next_request_id = 65535

            assert client.get_version() == ("1.0.0", 1)
            assert client._next_request_id == 65536

            with pytest.raises(
                RuntimeError,
                match="Pico request ID limit reached",
            ):
                client.get_version()

            connection.write.assert_called_once_with(command)
            connection.readline.assert_called_once()

            assert client._next_request_id == 65536
        finally:
            client.close()


def test_get_config_handles_request_id_exhaustion() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value

        command = b"65535 GET\n"

        connection.write.return_value = len(command)
        connection.readline.return_value = (
            b"65535 OK GET DISTANCE 1000\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            client._next_request_id = 65535

            assert client.get_config() == ("DISTANCE", 1000)
            assert client._next_request_id == 65536

            with pytest.raises(
                RuntimeError,
                match="Pico request ID limit reached",
            ):
                client.get_config()

            connection.write.assert_called_once_with(command)
            connection.readline.assert_called_once()

            assert client._next_request_id == 65536
        finally:
            client.close()


def test_set_distance_handles_request_id_exhaustion() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value

        command = b"65535 DISTANCE 1000\n"

        connection.write.return_value = len(command)
        connection.readline.return_value = (
            b"65535 OK DISTANCE 1000\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            client._next_request_id = 65535

            client.set_distance(1000)
            assert client._next_request_id == 65536

            with pytest.raises(
                RuntimeError,
                match="Pico request ID limit reached",
            ):
                client.set_distance(1000)

            connection.write.assert_called_once_with(command)
            connection.readline.assert_called_once()

            assert client._next_request_id == 65536
        finally:
            client.close()


def test_set_no_echo_handles_request_id_exhaustion() -> None:
    with patch(
        "embedded_hil.adapters.real.pico_usb_client.serial.Serial"
    ) as mock_serial:
        connection = mock_serial.return_value

        command = b"65535 NO_ECHO\n"

        connection.write.return_value = len(command)
        connection.readline.return_value = (
            b"65535 OK NO_ECHO\n"
        )

        client = PicoUsbClient(port="/dev/ttyACM0")
        client.connect()

        try:
            client._next_request_id = 65535

            client.set_no_echo()
            assert client._next_request_id == 65536

            with pytest.raises(
                RuntimeError,
                match="Pico request ID limit reached",
            ):
                client.set_no_echo()

            connection.write.assert_called_once_with(command)
            connection.readline.assert_called_once()

            assert client._next_request_id == 65536
        finally:
            client.close()
