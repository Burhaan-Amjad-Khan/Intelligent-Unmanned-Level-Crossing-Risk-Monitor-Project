"""Serial link to the bench approach sensor (Arduino / Raspberry Pi Pico).

The node sends one JSON object per line at ~10 Hz and accepts simple JSON commands.
Everything here is optional: without a device the app keeps working with camera-only
detections and clearly reports that no approach feed is available.
"""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass
from typing import Callable

try:  # pyserial is optional so the app still starts without it
    import serial
    from serial.tools import list_ports

    SERIAL_AVAILABLE = True
except ImportError:  # pragma: no cover - depends on the environment
    serial = None
    list_ports = None
    SERIAL_AVAILABLE = False

DEFAULT_BAUD = 115200
STALE_SECONDS = 2.0
MAX_LINES_PER_POLL = 40


@dataclass(frozen=True)
class SensorState:
    """Latest reading from the approach sensor node."""

    approach: bool = False
    distance_cm: float | None = None
    barrier: str = "unknown"
    updated: float = 0.0
    error: str | None = None

    @property
    def received(self) -> bool:
        return self.updated > 0

    def age(self, now: float | None = None) -> float | None:
        if not self.received:
            return None
        return max(0.0, (now if now is not None else time.monotonic()) - self.updated)


def available_ports() -> list[str]:
    if not SERIAL_AVAILABLE:
        return []
    try:
        return sorted(port.device for port in list_ports.comports())
    except Exception:
        return []


class HardwareLink:
    """Line-based JSON link with tolerant parsing and readable failures."""

    def __init__(self, port: str | None = None, baud: int = DEFAULT_BAUD,
                 timeout: float = 0.2, serial_factory: Callable | None = None):
        self.port = port
        self.baud = baud
        self.timeout = timeout
        self._factory = serial_factory or (serial.Serial if SERIAL_AVAILABLE else None)
        self._connection = None
        self.state = SensorState()
        self.error: str | None = None
        self.last_command: str | None = None
        # The pipeline thread and the sidebar can poll at the same time; serialise the port.
        self._lock = threading.Lock()

    @property
    def connected(self) -> bool:
        if self._connection is None:
            return False
        return bool(getattr(self._connection, "is_open", True))

    def connect(self, port: str | None = None) -> bool:
        self.close()
        target = port or self.port
        if not target:
            self.error = "No serial port selected. Connect the sensor node, then choose its port."
            return False
        if self._factory is None:
            self.error = "pyserial is not installed. Run: pip install pyserial"
            return False
        try:
            self._connection = self._factory(target, self.baud, timeout=self.timeout)
            self.port = target
            self.error = None
            self.state = SensorState(updated=time.monotonic())
            return True
        except Exception as exc:
            self._connection = None
            self.error = (
                f"Could not open {target}: {exc}. Check the cable and port, close the Arduino "
                "serial monitor, and on Linux add your user to the 'dialout' group."
            )
            return False

    def close(self) -> None:
        connection, self._connection = self._connection, None
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass
        self.state = SensorState()

    def poll(self, now: float | None = None) -> SensorState:
        with self._lock:
            return self._poll(now)

    def _poll(self, now: float | None = None) -> SensorState:
        now = time.monotonic() if now is None else now
        if not self.connected:
            return self.state
        try:
            for _ in range(MAX_LINES_PER_POLL):
                raw = self._connection.readline()
                if not raw:
                    break
                self._handle(raw.decode("utf-8", "replace").strip(), now)
        except Exception as exc:
            self.error = f"Serial read failed: {exc}"
            self.close()
            return self.state

        if self.state.received and now - self.state.updated > STALE_SECONDS:
            return SensorState(
                approach=False,
                distance_cm=self.state.distance_cm,
                barrier=self.state.barrier,
                updated=self.state.updated,
                error="Sensor readings are stale; treating the crossing as unknown (no approach).",
            )
        return self.state

    def send(self, payload: dict) -> bool:
        with self._lock:
            return self._send(payload)

    def _send(self, payload: dict) -> bool:
        if not self.connected:
            return False
        try:
            self._connection.write((json.dumps(payload) + "\n").encode("utf-8"))
            self._connection.flush()
            self.last_command = json.dumps(payload)
            return True
        except Exception as exc:
            self.error = f"Serial write failed: {exc}"
            return False

    def alert(self, level: str) -> bool:
        return self.send({"cmd": "alert", "level": level})

    def _handle(self, line: str, now: float) -> None:
        if not line:
            return
        try:
            payload = json.loads(line)
        except ValueError:
            return  # boot noise, debug prints and partial lines are ignored
        if not isinstance(payload, dict):
            return
        if payload.get("type") == "pong":
            self.state = SensorState(
                approach=self.state.approach,
                distance_cm=self.state.distance_cm,
                barrier=self.state.barrier,
                updated=now,
            )
            return
        if "distance_cm" not in payload and "approach" not in payload:
            return
        try:
            distance = float(payload["distance_cm"]) if payload.get("distance_cm") is not None else None
        except (TypeError, ValueError):
            distance = None
        self.state = SensorState(
            approach=bool(payload.get("approach", False)),
            distance_cm=distance,
            barrier=str(payload.get("barrier", "unknown")),
            updated=now,
        )
        self.error = None
