# Troubleshooting

## `raw_bytes=0`

The PC opened the COM port but received no serial bytes.

Check:

- PlatformIO serial monitor is closed
- correct COM port is used
- ESP32 firmware was uploaded
- ESP32 reset was pressed after upload
- `SERIAL_BAUD` matches the Python `--baud`

Use:

```powershell
python -m voice_array.sniff_serial --port COM5 --baud 921600 --seconds 5
```

## Wrong COM Port

The recorder prints available ports:

```text
available_ports=COM1(...), COM5(USB-Enhanced-SERIAL CH343)
```

Use the CH343 port:

```powershell
--port COM5
```

## `decoded_packets=0` But `raw_bytes>0`

The PC received bytes, but they were not valid `M2CH` packets.

Likely causes:

- wrong firmware uploaded
- wrong baud rate
- serial output is readable debug text instead of binary packets
- `Serial` routed to a different USB port

Important fix for the tested CH343 port:

```ini
ARDUINO_USB_CDC_ON_BOOT=0
```

## WAV File Is 44 Bytes

A 44-byte WAV contains only a header and no audio.

This means:

```text
decoded_packets=0
samples=0
```

Fix serial capture before testing Deepgram.

## `packet_status_counts={1: ...}`

This means valid packets arrived, but the ESP32 firmware reports I2S read
failure.

Check:

- microphone power
- SCK/BCLK wiring
- WS/LRCLK wiring
- SD wiring
- correct GPIO pins
- INMP441 modules are powered from 3V3

## One Mic Is Silent

Likely causes:

- `L/R` pin is floating
- both mics have same `L/R` setting
- silent mic SD is not connected
- silent mic has no 3V3/GND
- mic module is damaged
- left/right slots are reversed

## Live Deepgram Shows No Text

Check:

- `DEEPGRAM_API_KEY` is set
- serial capture works first with `record_serial`
- you are speaking close enough to the mics
- firmware is in binary mode
- COM port is not open in PlatformIO monitor

Run this first:

```powershell
python -m voice_array.record_serial fresh_test.wav --port COM5 --seconds 5 --channels 2
```

Only test live mode after WAV recording works.

## Windows Serial Exception At Shutdown

Observed:

```text
GetOverlappedResult failed ... Access is denied
```

The live script now catches this and exits cleanly. If it happens again, close
other serial monitors and rerun.

## ESP32-S3 3-Bus Question

ESP32-S3 has two I2S peripherals, not three.

So this is valid:

```text
2 I2S buses * 2 INMP441 mics = 4 mics
```

This is not valid on ESP32-S3:

```text
3 I2S buses * 2 INMP441 mics = 6 mics
```

