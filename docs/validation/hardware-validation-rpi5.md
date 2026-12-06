# Raspberry Pi 5 Hardware Validation

## Test environment

- Host: Raspberry Pi 5
- OS: Raspberry Pi OS (Linux)
- Python: 3.13.5
- Test framework: pytest 9.2.0
- USB infrastructure: powered 16-port USB hub
- UART adapter: FT232R (VID 0403, PID 6001)
- FT232R serial number: A5069RR4
- Relay controller: LCUS-4 (CH340, VID 1A86, PID 7523)

## Validation results

| Test | Result | Evidence |
|---|---|---|
| FT232R USB discovery | PASS | VID/PID/serial discovery |
| FT232R UART loopback | PASS | TX/RX payload match |
| LCUS-4 channel 1-4 switching | PASS | LED, audible clicks, multimeter |
| Simultaneous UART port opening | PASS | FT232R and LCUS-4 opened |
| Combined UART and relay test | PASS | UART loopback and relay commands |
| Automated UART/relay integration | PASS | 8 UART payload checks across relay ON/OFF states |
| Repeated UART/relay test | PASS | 20/20 loopback cycles |
| USB disconnect detection | PASS | SerialException, Errno 5 |
| USB rediscovery | PASS | Device found after reconnection |
| Same-adapter recovery | PASS | Explicit close/open and successful loopback |
| Post-reboot USB discovery | PASS | Both by-id device paths available after reboot |
| Post-reboot hardware regression | PASS | 6 passed, 199 deselected |
| Software regression | PASS | Latest local: 201 passed, 7 deselected |

## Hardware regression

FT232R requires a TX-RX loopback jumper.
Relay outputs must remain disconnected from external loads.

```bash
HIL_SERIAL_PORT="/dev/serial/by-id/usb-FTDI_FT232R_USB_UART_A5069RR4-if00-port0" \
HIL_RELAY_PORT="/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0" \
python -m pytest -o addopts='' -m hil -v
```

Observed result after reboot:

- 6 passed
- 199 deselected
- Duration: 5.86 seconds

Test coverage:

- FT232R UART loopback
- LCUS-4 channel switching (4 parametrized tests)
- Combined UART and relay integration

## Automated UART and relay integration

Test file:

`tests/hil/test_uart_relay_integration.py`

The test opens the FT232R UART interface while using
the LCUS-4 relay fixture.

For each of the four relay channels:

1. Enable the relay channel.
2. Verify a UART loopback payload.
3. Disable the relay channel.
4. Verify another UART loopback payload.

Observed result:

- 1 passed
- Duration: 1.66 seconds
- 8 successful UART payload comparisons
- Relay clicks and status LEDs manually observed

This validates sequential UART communication during
relay ON/OFF states, not continuous UART traffic
during physical contact transitions.

Relay contact feedback is not measured automatically.

## Post-reboot USB validation

One controlled Raspberry Pi 5 reboot was performed.

SSH connectivity was restored successfully.

USB device mapping before reboot:

| Device | Linux device |
|---|---|
| FT232R | /dev/ttyUSB0 |
| LCUS-4 | /dev/ttyUSB1 |

USB device mapping after reboot:

| Device | Linux device |
|---|---|
| FT232R | /dev/ttyUSB1 |
| LCUS-4 | /dev/ttyUSB0 |

The Linux ttyUSB assignments changed after reboot.

Both `/dev/serial/by-id/` paths remained available
and resolved to the corresponding devices.

The complete hardware regression suite passed after
reboot without manually reconnecting USB devices.

This confirms successful recovery of device
availability for one tested reboot cycle.

Repeated reboot reliability and automatic recovery
from runtime USB disconnection remain unverified.


## Physical USB disconnect/reconnect validation — 2026-11-28

A controlled physical disconnect/reconnect test was performed
on the FT232R adapter connected to the powered USB hub.

Test sequence:

1. Confirmed FT232R and LCUS-4 availability via /dev/serial/by-id/.
2. Started Linux kernel monitoring using sudo dmesg -w.
3. Physically disconnected only the FT232R adapter.
4. Confirmed USB disconnect detection by the Linux kernel.
5. Reconnected FT232R to the same USB hub port.
6. Confirmed USB re-enumeration and serial number A5069RR4.
7. Verified restoration of the persistent /dev/serial/by-id/ path.
8. Executed the physical UART TX-RX loopback test.

Observed results:

- USB disconnect detected: PASS
- USB reconnect detected: PASS
- FT232R re-enumerated as /dev/ttyUSB1
- Persistent device path restored: PASS
- LCUS-4 remained available as /dev/ttyUSB0
- Physical UART loopback: 1 passed in 0.04 seconds

Kernel warning observed during reconnect:

    ftdi_sio ttyUSB1: Unable to read latency timer: -32

The warning did not prevent the subsequent UART loopback test
from passing. Its cause has not been investigated.

Validation scope:

- Physical USB disconnect/reconnect: verified
- Linux device rediscovery: verified
- UART communication after reconnect: verified
- Automatic application-level reconnection: not verified
- Recovery of an already-open serial connection: verified separately
  via explicit close/open in the runtime USB recovery test
- Repeated disconnect/reconnect reliability: not verified


## Runtime USB disconnect/recovery validation — 2026-11-28

Test file:

`tests/hardware/test_serial_runtime_disconnect.py`

A controlled physical USB disconnect/reconnect test was
performed while RealSerialAdapter held an open UART connection.

Test environment:

- Host: Raspberry Pi 5
- UART: FT232R, serial number A5069RR4
- Connection: powered USB hub
- UART configuration: 115200 baud, 1.0-second timeout
- TX-RX loopback jumper installed

Test sequence:

1. Open FT232R using RealSerialAdapter.
2. Verify initial UART loopback.
3. Physically disconnect FT232R while the port remains open.
4. Attempt UART write and verify an exception is raised.
5. Reconnect FT232R to the USB hub.
6. Explicitly call adapter.close() and adapter.open().
7. Verify UART loopback using the same adapter instance.

Observed results:

- Initial UART loopback: PASS
- Runtime USB disconnect detection: PASS
- Manual recovery using close/open: PASS
- UART loopback after recovery: PASS
- pytest: 1 passed in 96.04 seconds

The test duration includes manual operator interaction.

Validation limitations:

- The test accepts SerialException or OSError.
- The exact exception type was not recorded.
- Recovery requires explicit close/open.
- Automatic reconnection is not implemented.
- Recovery timing and repeated disconnect cycles are not verified.
- This test does not validate communication with the actual DUT.


## Software regression

```bash
python -m pytest -q
```

Latest verified GitHub Actions results for commit `dabbc90`:

- pytest: 201 passed, 6 deselected
- mypy: Success, no issues found in 29 source files

Latest local software regression after adding the runtime
USB disconnect test:

- pytest: 201 passed, 7 deselected
- Duration: 0.34 seconds

The 7 physical HIL tests are deselected in the latest local
software regression. The previous GitHub Actions run at
commit dabbc90 excluded 6 physical HIL tests.
Physical hardware validation is performed separately on Raspberry Pi 5.


## Validation limitations

- Relay get_channel() reports commanded state, not physical contact feedback.
- Physical contact switching was manually verified with a multimeter in earlier validation.
- Relay clicks and LEDs were observed during the combined test.
- Automatic USB reconnection is not implemented or verified; manual runtime recovery has been validated.
- Same-adapter recovery via explicit close/open is physically verified; automatic reconnection remains unimplemented.
- Only one controlled reboot cycle has been validated.
- Long-duration stress testing has not been performed.
- UART communication with the actual DUT has not yet been verified.
- Continuous concurrent UART traffic and relay switching have not been verified.
- Relay operation under external electrical load has not been verified.

## Next validation targets

1. USB disconnect and recovery test automation.
2. UART communication with the ESP32-S3 DUT.
3. Hardware feedback for relay contact verification.
4. Long-duration reliability testing.
5. Repeated reboot and USB enumeration reliability testing.

## Physical USB infrastructure validation — 2026-12-05

A controlled USB disconnect/reconnect validation was performed
on the Raspberry Pi 5 with a powered 16-port USB hub.

Devices:

- FT232R UART: VID:PID 0403:6001, serial A5069RR4
- LCUS-4 relay: CH340, VID:PID 1A86:7523
- FT232R TX/RX connected for loopback
- LCUS-4 relay contacts disconnected from external loads

### FT232R results

- Initial discovery: /dev/ttyUSB2
- Detection after physical disconnect: None
- LCUS-4 remained available during disconnect
- Rediscovery after reconnect: /dev/ttyUSB1
- Persistent by-id identity retained
- UART loopback after reconnect: PASS
- Payload: USB_RECONNECT_TEST

### LCUS-4 results

- Initial discovery: /dev/ttyUSB0
- Detection after physical disconnect: None
- FT232R remained available during disconnect
- Rediscovery after reconnect: /dev/ttyUSB0
- Serial port open/close after reconnect: PASS
- Channel 1 ON/OFF commands: PASS
- Relay click and status indicator: manually confirmed

### USB identification findings

FT232R provides a unique USB serial number, A5069RR4.

The LCUS-4 CH340 reports ID_SERIAL=1a86_USB_Serial
without an ID_SERIAL_SHORT value.

Both devices expose /dev/serial/by-id/ and
/dev/serial/by-path/ symbolic links.

The current VID/PID discovery rejects ambiguous matches.
Physical USB path identification may be useful if multiple
CH340 devices are introduced.

### Validation scope and limitations

- Physical disconnect detection: PASS for both adapters
- Rediscovery after reconnect: PASS for both adapters
- Functional communication after reconnect: PASS
- No Raspberry Pi reboot was required
- Recovery used fresh discovery and new adapter connections
- Automatic recovery of an active connection was not tested
  in this validation session
- Relay contact state was not electrically measured
  in this validation session
- Repeated reconnect cycles and long-duration reliability
  remain unverified

## HILSession runtime UART disconnect validation — 2026-12-06

A controlled physical FT232R USB disconnect was performed
during an active HILSession on Raspberry Pi 5.

### Test configuration

- Host: Raspberry Pi 5
- UART: FT232R, serial A5069RR4, TX/RX loopback
- Relay: LCUS-4, CH340 USB interface
- Camera: Raspberry Pi Camera Module 3, 640x480 RGB888
- Relay contacts: no external electrical loads
- Configuration: configs/bench.rpi5.example.yaml
- Test: tests/hil/test_hil_session_runtime_disconnect.py

### Runtime disconnect test

Command:

    HIL_RUNTIME_DISCONNECT=1 pytest -v -s -o addopts="" tests/hil/test_hil_session_runtime_disconnect.py

Results:

- Initial HILSession initialization: PASS
- UART loopback before disconnect: PASS
- Camera frame capture: PASS
- Relay channel 1 ON/OFF commands: PASS
- Physical FT232R USB disconnect: performed manually
- UART write failure after disconnect: detected
- Exception propagation through HILSession: PASS
- UART adapter closed: PASS
- Relay adapter closed: PASS
- Camera adapter closed: PASS
- Overall result: 1 passed, 1 warning (25.78 seconds)

### Recovery validation

FT232R was manually reconnected after the failed session.

The device was rediscovered using its persistent USB identity:

    usb-FTDI_FT232R_USB_UART_A5069RR4-if00-port0

A new HILSession was then validated using:

    pytest -v -s -o addopts="" -m hil tests/hil/test_hil_session_smoke.py

Results:

- New HILSession initialization: PASS
- UART loopback: PASS
- Camera capture: PASS
- Relay commands: PASS
- Overall result: 1 passed, 1 warning (1.15 seconds)

### Conclusions and limitations

- Active-session UART disconnect handling: PASS
- Software resource cleanup after UART failure: PASS
- New-session operation after manual USB reconnect: PASS
- Automatic recovery within the same HILSession: not implemented
- Physical relay contact state during cleanup: not measured
- Repeated disconnect/reconnect stress testing: not performed
- Actual ESP32-S3 DUT communication: not tested

Both test runs reported a Picamera2 setDaemon()
DeprecationWarning from the installed system package.
The warning did not cause either test to fail.

## Raspberry Pi 5 reboot recovery validation — 2026-12-06

A controlled Raspberry Pi 5 reboot was performed to verify
hardware rediscovery and HILSession operation after system startup.

### Validation procedure

- Raspberry Pi 5 rebooted using sudo reboot
- SSH connection successfully re-established
- USB device identities checked using /dev/serial/by-id/
- Camera detection checked using rpicam-hello --list-cameras
- Physical HILSession smoke test executed after reboot

### Hardware identification after reboot

- FT232R UART, serial A5069RR4: detected as /dev/ttyUSB1
- LCUS-4 CH340 USB relay: detected as /dev/ttyUSB0
- Camera Module 3, IMX708: detected as camera 0
- Persistent USB by-id links: present for both serial devices

### HIL smoke test

Command:

    pytest -v -s -o addopts="" -m hil tests/hil/test_hil_session_smoke.py

Results:

- Physical HILSession smoke test: PASS
- Camera initialization through Picamera2: PASS
- Relay channel 1 switching: manually confirmed by click and LED
- Overall result: 1 passed, 1 warning (1.41 seconds)

### Conclusions and limitations

- Raspberry Pi reboot and SSH reconnection: PASS
- USB device rediscovery after reboot: PASS
- Camera detection after reboot: PASS
- Physical HILSession operation after reboot: PASS
- Manual hardware reconfiguration after reboot: not required
- Automatic test execution on system startup: not tested
- Operation without network connectivity: not tested
- Relay contact state: not electrically measured
- Long-duration and repeated reboot testing: not performed

The Picamera2 setDaemon() DeprecationWarning was observed
again and did not affect the test result.
