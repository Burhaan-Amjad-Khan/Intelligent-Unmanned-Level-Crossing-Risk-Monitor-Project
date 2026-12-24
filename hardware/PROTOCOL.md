# Serial protocol v1 — app ⇄ approach-sensor node

Authoritative spec for the line-based JSON link between the Risk Monitor app
(`hardware/serial_link.py`) and the Arduino Nano node
(`hardware/firmware/level_crossing_nano.ino`).

## Physical layer

| Parameter | Value |
|-----------|-------|
| Transport | USB serial (CDC ACM / CH340 on clones) |
| Baud | 115200 |
| Frame | 8N1 |
| Framing | One JSON object per line, `\n` terminated (accept `\r\n`) |
| Direction | Full duplex — both sides may send at any time |

## Node → app telemetry (≈8 Hz)

```json
{"approach":true,"distance_cm":142.5,"barrier":"open","ir1":0,"ir2":1,"voltage_ok":true}
```

| Field | Type | Meaning |
|-------|------|---------|
| `approach` | bool | A train approach is latched (IR1 beam, distance threshold, not yet cleared) |
| `distance_cm` | number or `null` | Median-filtered HC-SR04 reading; `null` when nothing is in range |
| `barrier` | `"open"` / `"closed"` | Barrier-arm switch state |
| `ir1`, `ir2` | 0/1 | Raw beam states (debug; ignored by the app) |
| `voltage_ok` | bool | 5 V rail ≥ 4.6 V (debug; ignored by the app) |

Rules:

- Extra unknown fields are allowed and ignored — extend freely, never remove/rename.
- `distance_cm` may be `null`; the app renders it as "no reading".
- Missing `approach` defaults to `false`, missing `barrier` to `"unknown"` on the app side.

## App → node commands

| Command | Effect |
|---------|--------|
| `{"cmd":"alert","level":"SAFE"}` | Green LED, buzzer off |
| `{"cmd":"alert","level":"CAUTION"}` | Amber LED, slow beep (≈1.1 Hz) |
| `{"cmd":"alert","level":"HIGH RISK"}` | Red LED blinking + urgent horn (≈4 Hz), synchronized |
| `{"cmd":"ping"}` | Node replies `{"type":"pong"}` |

The app sends `alert` on every risk-state change (mirrored from the pipeline) and treats
any incoming line it cannot parse as noise (boot garbage, debug prints) — silently dropped.

## Timing and failure behaviour

- **Telemetry cadence:** ≥1 Hz expected; the app marks readings *stale* after **2 s**
  without a line and falls back to "no approach" with a visible warning.
- **Reconnect:** the app closes the port on a serial exception; press Connect again.
- **Port ownership:** only one program may hold the port — close the Arduino Serial
  Monitor before connecting from the app.
- **Loop-back safety:** the node must never emit a `{"cmd":…}` line and the app never
  acts on telemetry lines, so accidental loops cannot occur.

## Versioning

Protocol changes bump the minor version in both `PROTOCOL.md` and the firmware header,
and must keep old-field semantics intact so older nodes keep working.
