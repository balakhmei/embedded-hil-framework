
import pytest

from embedded_hil.config.validation import validate_bench_config


@pytest.mark.parametrize(
    "baudrate",
    [0, -9600, "fast", True, False],
)
def test_validate_bench_config_rejects_invalid_baudrate(
    baudrate: int | str,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": baudrate,
            }
        }
    }

    with pytest.raises(ValueError, match="baudrate"):
        validate_bench_config(config)

def test_validate_bench_config_accepts_valid_baudrate() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
        }
    }

    validate_bench_config(config)

@pytest.mark.parametrize(
    "channels",
    [0, -1, "four", True, False],
)
def test_validate_bench_config_rejects_invalid_relay_channels(
    channels: int | str | bool,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": channels,
            },
        }
    }

    with pytest.raises(ValueError, match="channels"):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_relay() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            }
        }
    }

    with pytest.raises(ValueError, match="relay"):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_uart() -> None:
    config = {
        "hardware": {
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            }
        }
    }

    with pytest.raises(ValueError, match="uart"):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_hardware() -> None:
    config: dict[str, object] = {}

    with pytest.raises(
        ValueError,
        match="Missing hardware configuration",
    ):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_baudrate() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
        }
    }

    with pytest.raises(ValueError, match="baudrate"):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_relay_channels() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
            },
        }
    }

    with pytest.raises(ValueError, match="channels"):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "hardware",
    [None, [], "invalid", 123],
)
def test_validate_bench_config_rejects_invalid_hardware_type(
    hardware: object,
) -> None:
    config = {"hardware": hardware}

    with pytest.raises(ValueError, match="hardware must be a mapping"):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "uart",
    [None, [], "invalid", 123],
)
def test_validate_bench_config_rejects_invalid_uart_type(
    uart: object,
) -> None:
    config = {
        "hardware": {
            "uart": uart,
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
        }
    }

    with pytest.raises(ValueError, match="uart must be a mapping"):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "relay",
    [None, [], "invalid", 123],
)
def test_validate_bench_config_rejects_invalid_relay_type(
    relay: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": relay,
        }
    }

    with pytest.raises(ValueError, match="relay must be a mapping"):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_uart_driver() -> None:
    config = {
        "hardware": {
            "uart": {
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
        }
    }

    with pytest.raises(ValueError, match="Missing UART configuration: driver"):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_uart_port() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
        }
    }

    with pytest.raises(ValueError, match="Missing UART configuration: port"):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_relay_driver() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "channels": 4,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Missing relay configuration: driver",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "driver",
    [None, "", "unknown_driver", 123, True],
)
def test_validate_bench_config_rejects_invalid_uart_driver(
    driver: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": driver,
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
        }
    }

    with pytest.raises(ValueError, match="Invalid UART driver"):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "driver",
    [None, "", "unknown_driver", 123, True],
)
def test_validate_bench_config_rejects_invalid_relay_driver(
    driver: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": driver,
                "channels": 4,
            },
        }
    }

    with pytest.raises(ValueError, match="Invalid relay driver"):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "port",
    [None, "", "   ", 123, True, []],
)
def test_validate_bench_config_rejects_invalid_uart_port(
    port: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": port,
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
        }
    }

    with pytest.raises(ValueError, match="Invalid UART port"):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "port",
    [
        "auto",
        "/dev/ttyUSB0",
        "/dev/serial/by-id/usb-FTDI_FT232R",
    ],
)
def test_validate_bench_config_accepts_valid_uart_port(
    port: str,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": port,
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
        }
    }

    validate_bench_config(config)

def test_validate_bench_config_accepts_valid_camera() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "camera": {
                "driver": "picamera2",
                "camera_index": 0,
                "width": 640,
                "height": 480,
            },
        }
    }

    validate_bench_config(config)

@pytest.mark.parametrize(
    "driver",
    [None, "", "opencv", "unknown_driver", 123, True],
)
def test_validate_bench_config_rejects_invalid_camera_driver(
    driver: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "camera": {
                "driver": driver,
                "camera_index": 0,
                "width": 640,
                "height": 480,
            },
        }
    }

    with pytest.raises(ValueError, match="Invalid camera driver"):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "parameter",
    ["width", "height"],
)
@pytest.mark.parametrize(
    "value",
    [0, -1, "640", None, True, False, 640.5],
)
def test_validate_bench_config_rejects_invalid_camera_dimensions(
    parameter: str,
    value: object,
) -> None:
    camera = {
        "driver": "picamera2",
        "camera_index": 0,
        "width": 640,
        "height": 480,
    }

    camera[parameter] = value

    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "camera": camera,
        }
    }

    with pytest.raises(
        ValueError,
        match="Camera width and height must be positive integers",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "camera_index",
    [-1, "0", None, True, False, 0.5],
)
def test_validate_bench_config_rejects_invalid_camera_index(
    camera_index: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "camera": {
                "driver": "picamera2",
                "camera_index": camera_index,
                "width": 640,
                "height": 480,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Camera index must be a non-negative integer",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize("autofocus", [True, False])
def test_validate_bench_config_accepts_valid_camera_autofocus(
    autofocus: bool,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "camera": {
                "driver": "picamera2",
                "camera_index": 0,
                "width": 640,
                "height": 480,
                "autofocus": autofocus,
            },
        }
    }

    validate_bench_config(config)

@pytest.mark.parametrize(
    "autofocus",
    [None, 0, 1, "true", "false", [], {}],
)
def test_validate_bench_config_rejects_invalid_camera_autofocus(
    autofocus: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "camera": {
                "driver": "picamera2",
                "camera_index": 0,
                "width": 640,
                "height": 480,
                "autofocus": autofocus,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Camera autofocus must be a boolean",
    ):
        validate_bench_config(config)

def test_validate_bench_config_accepts_valid_distance_emulator() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "/dev/ttyACM0",
                "baudrate": 115200,
                "timeout": 3.0,
            },
        }
    }

    validate_bench_config(config)

def test_validate_bench_config_accepts_minimal_distance_emulator() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "/dev/ttyACM0",
            },
        }
    }

    validate_bench_config(config)

@pytest.mark.parametrize(
    "distance_emulator",
    [None, [], "invalid", 123, True, False],
)
def test_validate_bench_config_rejects_invalid_distance_emulator_type(
    distance_emulator: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": distance_emulator,
        }
    }

    with pytest.raises(
        ValueError,
        match="distance_emulator must be a mapping",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "driver",
    [None, "", "unknown_driver", 123, True, False],
)
def test_validate_bench_config_rejects_invalid_distance_emulator_driver(
    driver: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": driver,
                "port": "/dev/ttyACM0",
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Invalid distance emulator driver",
    ):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_distance_emulator_driver() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "port": "/dev/ttyACM0",
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Missing distance emulator configuration: driver",
    ):
        validate_bench_config(config)

def test_validate_bench_config_rejects_missing_distance_emulator_port() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Missing distance emulator configuration: port",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "port",
    [None, "", "   ", "\t", 123, 1.5, True, False, [], {}],
)
def test_validate_bench_config_rejects_invalid_distance_emulator_port(
    port: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": port,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Invalid distance emulator port",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "baudrate",
    [None, 0, -9600, 115200.0, "115200", "", True, False, [], {}],
)
def test_validate_bench_config_rejects_invalid_distance_emulator_baudrate(
    baudrate: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "/dev/ttyACM0",
                "baudrate": baudrate,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Invalid distance emulator baudrate",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "timeout",
    [
        None,
        0,
        0.0,
        -1,
        -0.5,
        "3.0",
        "",
        True,
        False,
        [],
        {},
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_validate_bench_config_rejects_invalid_distance_emulator_timeout(
    timeout: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "/dev/ttyACM0",
                "timeout": timeout,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Invalid distance emulator timeout",
    ):
        validate_bench_config(config)

def test_validate_bench_config_accepts_distance_emulator_auto_discovery() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "auto",
                "vid": 0x2E8A,
                "pid": 0x0005,
            },
        }
    }

    validate_bench_config(config)

def test_validate_bench_config_accepts_distance_emulator_auto_discovery_with_serial_number() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "auto",
                "vid": 0x2E8A,
                "pid": 0x0005,
                "serial_number": "PICO-TEST-001",
            },
        }
    }

    validate_bench_config(config)

@pytest.mark.parametrize(
    "usb_config",
    [
        {},
        {"vid": 0x2E8A},
        {"pid": 0x0005},
    ],
)
def test_validate_bench_config_rejects_missing_distance_emulator_vid_pid(
    usb_config: dict[str, int],
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "auto",
                **usb_config,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Distance emulator auto discovery requires VID and PID",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize("field", ["vid", "pid"])
@pytest.mark.parametrize(
    "value",
    [
        None,
        -1,
        0x10000,
        1.5,
        "0x2E8A",
        "",
        True,
        False,
        [],
        {},
    ],
)
def test_validate_bench_config_rejects_invalid_distance_emulator_vid_pid(
    field: str,
    value: object,
) -> None:
    usb_config: dict[str, object] = {
        "vid": 0x2E8A,
        "pid": 0x0005,
    }

    usb_config[field] = value

    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "auto",
                **usb_config,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Distance emulator VID and PID must be 16-bit integers",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize("vid", [0x0000, 0xFFFF])
@pytest.mark.parametrize("pid", [0x0000, 0xFFFF])
def test_validate_bench_config_accepts_distance_emulator_vid_pid_boundaries(
    vid: int,
    pid: int,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "auto",
                "vid": vid,
                "pid": pid,
            },
        }
    }

    validate_bench_config(config)

@pytest.mark.parametrize(
    "serial_number",
    [
        None,
        "",
        "   ",
        "\t",
        "\n",
        123,
        1.5,
        True,
        False,
        [],
        {},
    ],
)
def test_validate_bench_config_rejects_invalid_distance_emulator_serial_number(
    serial_number: object,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "auto",
                "vid": 0x2E8A,
                "pid": 0x0005,
                "serial_number": serial_number,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Distance emulator serial_number must be a non-empty string",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "baudrate",
    [9600, 57600, 115200, 230400],
)
@pytest.mark.parametrize(
    "timeout",
    [1, 3, 0.1, 3.0, 5.5],
)
def test_validate_bench_config_accepts_distance_emulator_baudrate_and_timeout(
    baudrate: int,
    timeout: int | float,
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "/dev/ttyACM0",
                "baudrate": baudrate,
                "timeout": timeout,
            },
        }
    }

    validate_bench_config(config)

def test_validate_bench_config_rejects_distance_emulator_timeout_overflow() -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "/dev/ttyACM0",
                "timeout": 10**400,
            },
        }
    }

    with pytest.raises(
        ValueError,
        match="Invalid distance emulator timeout",
    ):
        validate_bench_config(config)

@pytest.mark.parametrize(
    "usb_config",
    [
        {"vid": 0x2E8A, "pid": 0x0005},
        {"vid": -1},
        {"pid": 0x10000},
        {"serial_number": ""},
        {
            "vid": None,
            "pid": None,
            "serial_number": None,
        },
        {
            "vid": "invalid",
            "pid": True,
            "serial_number": 123,
        },
    ],
)
def test_validate_bench_config_ignores_distance_emulator_usb_fields_with_explicit_port(
    usb_config: dict[str, object],
) -> None:
    config = {
        "hardware": {
            "uart": {
                "driver": "pyserial",
                "port": "auto",
                "baudrate": 115200,
            },
            "relay": {
                "driver": "usb_relay",
                "channels": 4,
            },
            "distance_emulator": {
                "driver": "pico_hcsr04",
                "port": "/dev/ttyACM0",
                **usb_config,
            },
        }
    }

    validate_bench_config(config)
