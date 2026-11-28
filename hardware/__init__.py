"""Hardware support for the bench sensor node (optional)."""

from hardware.serial_link import HardwareLink, SensorState, available_ports

__all__ = ["HardwareLink", "SensorState", "available_ports"]
