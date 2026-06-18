# ESP32-S3 I2S Protocol Verification

This is a minimal reproducible protocol test, not a product prototype.

It does only three things:

1. Configure ESP32-S3 I2S0 and I2S1 as stereo RX buses.
2. Read fixed-size DMA blocks from each bus.
3. Write binary packetized raw PCM to serial.

There is no DSP, transcription, WiFi, SD-card logging, beamforming, or UI.

## ESP32-S3 Limitation

ESP32-S3 has two I2S peripherals: `I2S0` and `I2S1`. A three-I2S-bus test is not
valid on ESP32-S3. Six INMP441 microphones as three stereo I2S buses requires a
different MCU/audio interface.

## Wiring

Bus 0:

```text
front_left  SCK -> GPIO4
front_left  WS  -> GPIO5
front_left  SD  -> GPIO6
front_left  L/R -> GND

front_right SCK -> GPIO4
front_right WS  -> GPIO5
front_right SD  -> GPIO6
front_right L/R -> 3V3
```

Bus 1:

```text
rear_left   SCK -> GPIO15
rear_left   WS  -> GPIO16
rear_left   SD  -> GPIO17
rear_left   L/R -> GND

rear_right  SCK -> GPIO15
rear_right  WS  -> GPIO16
rear_right  SD  -> GPIO17
rear_right  L/R -> 3V3
```

All microphones:

```text
VDD -> 3V3
GND -> GND
```

## Serial Output

Baud rate: `3000000`

Each packet is:

```text
magic       4 bytes: "PV4C"
seq         uint32 little endian
frames      uint16 little endian
bus_count   uint8, always 2
status      uint8, bit 0 = bus0 read failed, bit 1 = bus1 read failed
bus0_bytes  uint16 little endian
bus1_bytes  uint16 little endian
payload     int32 little endian:
              bus0 stereo block, then bus1 stereo block
```

At 16 kHz, 4 channels, 32-bit samples, payload is about 2.048 Mbit/s before
serial framing overhead. This test uses 3 Mbaud serial and short captures.

## Host Validation

From the `dsp` folder:

```powershell
python -m voice_array.protocol_verify_capture verify.bin --port COM4 --seconds 5
```

The host script reports:

- decoded packet count
- missing sequence jumps
- bus read failures
- per-channel RMS
- likely silent channels
- likely duplicated channels
- pass/fail per bus

