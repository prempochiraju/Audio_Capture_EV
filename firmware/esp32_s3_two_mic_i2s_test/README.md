# ESP32-S3 Two-INMP441 I2S Test

Use this PlatformIO project to test only two INMP441 microphones on one I2S bus.

Open this folder in VS Code:

```text
firmware/esp32_s3_two_mic_i2s_test
```

PlatformIO should detect `platformio.ini` and compile `src/main.cpp`.

This project is configured for the CH343/UART USB port:

```ini
ARDUINO_USB_CDC_ON_BOOT=0
```

If you instead use the ESP32-S3 native USB port, change that flag to `1` and use
the new COM port that appears for native USB CDC.

## Wiring

Both microphones share clock and data lines:

```text
Mic 1 SCK -> GPIO4
Mic 1 WS  -> GPIO5
Mic 1 SD  -> GPIO6
Mic 1 L/R -> GND

Mic 2 SCK -> GPIO4
Mic 2 WS  -> GPIO5
Mic 2 SD  -> GPIO6
Mic 2 L/R -> 3V3

Both VDD -> 3V3
Both GND -> GND
```

This creates a stereo I2S pair:

```text
left channel  = Mic 1
right channel = Mic 2
```

## Notes

- This is enough to verify power, wiring, I2S clocking, channel order, and basic
  delay estimation.
- With only two mics, DOA is only one-dimensional: you can tell whether sound is
  closer to Mic 1 or Mic 2, not full 2D direction.
- Tap each mic gently and check which channel responds to confirm whether your
  breakout board maps `L/R -> GND` to left or right.

## PlatformIO

Build:

```powershell
pio run
```

Upload:

```powershell
pio run --target upload
```

Serial monitor:

```powershell
pio device monitor -b 115200
```

For wiring debug, set `PRINT_READABLE_LEVELS = true` in `src/main.cpp`. Then
the serial monitor prints readable left/right levels:

```text
L=123 R=98
```

Tap each microphone and confirm the matching side increases. For binary audio
capture, change `PRINT_READABLE_LEVELS` back to `false`.

The checked-in default is now recording mode:

```cpp
PRINT_READABLE_LEVELS = false
SERIAL_BAUD = 921600
```

In recording mode the serial output is binary audio, not readable text.
