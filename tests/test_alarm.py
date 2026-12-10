"""The optional audible alarm: rate limiting and bounded cooldown bookkeeping."""

from alerts.alarm import Alarm


def test_muted_alarm_never_fires():
    alarm = Alarm()
    alarm.muted = True
    assert alarm.trigger("key", 5.0) is None


def test_cooldown_suppresses_repeats():
    alarm = Alarm()
    first = alarm.trigger("key", 60.0)
    second = alarm.trigger("key", 60.0)
    assert first in {"system", "web"}
    assert second is None


def test_different_keys_fire_independently():
    alarm = Alarm()
    assert alarm.trigger("car", 60.0) is not None
    assert alarm.trigger("person", 60.0) is not None


def test_cooldown_table_is_capped():
    alarm = Alarm()
    for index in range(200):
        alarm.trigger(f"key-{index}", 1.0)
    assert len(alarm._last) <= Alarm.MAX_TRACKED_KEYS
