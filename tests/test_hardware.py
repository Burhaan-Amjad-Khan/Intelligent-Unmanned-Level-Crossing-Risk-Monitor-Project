import json

from hardware.serial_link import STALE_SECONDS, HardwareLink, available_ports
from risk_engine.risk_calculator import RiskCalculator


class FakeSerial:
    """Minimal stand-in for pyserial.Serial."""

    def __init__(self, port="COM3", baud=115200, timeout=0.2):
        self.port = port
        self.lines = []
        self.written = []
        self.is_open = True

    def readline(self):
        return self.lines.pop(0) if self.lines else b""

    def write(self, data):
        self.written.append(data.decode("utf-8"))
        return len(data)

    def flush(self):
        pass

    def close(self):
        self.is_open = False


def connected_link():
    port = FakeSerial()
    link = HardwareLink(serial_factory=lambda *args, **kwargs: port)
    assert link.connect("COM3") is True
    return link, port


def state_line(distance=88.0, approach=True, barrier="closed"):
    return (json.dumps({"type": "state", "distance_cm": distance,
                        "approach": approach, "barrier": barrier}) + "\n").encode()


def test_connect_requires_a_port():
    link = HardwareLink(serial_factory=lambda *a, **k: FakeSerial())
    assert link.connect("") is False
    assert "No serial port selected" in link.error


def test_connect_without_pyserial_explains_the_fix():
    link = HardwareLink(serial_factory=None)
    link._factory = None
    assert link.connect("COM3") is False
    assert "pyserial is not installed" in link.error


def test_poll_parses_state():
    link, port = connected_link()
    port.lines.append(state_line(88.0, True))
    state = link.poll(now=10.0)
    assert state.approach is True
    assert state.distance_cm == 88.0
    assert state.barrier == "closed"
    assert state.updated == 10.0
    assert state.age(10.5) == 0.5


def test_malformed_lines_are_ignored():
    link, port = connected_link()
    port.lines.extend([b"boot ok\n", b'{"type":"state","distance_cm":', state_line(40.0, True)])
    state = link.poll(now=5.0)
    assert state.distance_cm == 40.0
    assert link.error is None


def test_stale_sensor_stops_reporting_approach():
    link, port = connected_link()
    port.lines.append(state_line(60.0, True))
    link.poll(now=1.0)
    stale = link.poll(now=1.0 + STALE_SECONDS + 0.5)
    assert stale.approach is False
    assert stale.error and "stale" in stale.error.lower()


def test_alert_command_is_written():
    link, port = connected_link()
    assert link.alert("HIGH RISK") is True
    assert port.written == ['{"cmd": "alert", "level": "HIGH RISK"}\n']
    assert json.loads(link.last_command)["level"] == "HIGH RISK"


def test_disconnect_stops_sending():
    link, port = connected_link()
    link.close()
    assert link.connected is False
    assert link.alert("SAFE") is False


def test_available_ports_is_a_list():
    assert isinstance(available_ports(), list)


def test_sensor_approach_drives_high_risk():
    result = RiskCalculator().assess(
        [{"label": "car", "in_zone": True, "dwell": 2.0}], True, "HARDWARE SENSOR")
    assert result.state == "HIGH RISK"
    assert "hardware sensor" in result.reason.lower()
