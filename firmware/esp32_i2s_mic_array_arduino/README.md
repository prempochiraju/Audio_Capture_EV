# ESP32 Four-INMP441 Capture Prototype

This firmware is an Arduino-style ESP32 sketch for the ESP32 DevKit V1.

## Capture Strategy

The ESP32 has two I2S peripherals. Each I2S bus captures one stereo pair:

- I2S0: x-axis pair, left/right slots
- I2S1: y-axis pair, left/right slots

Each INMP441 shares BCLK and WS with its partner on the same bus. Tie one
microphone's L/R pin low and the other high so they occupy opposite stereo slots.

The two I2S peripherals are configured with the same sample rate and buffer
shape. They are read back-to-back and packetized as interleaved four-channel
PCM:

```text
x_negative, x_positive, y_negative, y_positive
```

Software synchronization in the Python DSP stage is still required because I2S0
and I2S1 are separate peripherals.

## Default Pins

Adjust these constants in the sketch to match your wiring:

```cpp
I2S0 BCLK: GPIO 26
I2S0 WS:   GPIO 25
I2S0 DIN:  GPIO 33

I2S1 BCLK: GPIO 14
I2S1 WS:   GPIO 27
I2S1 DIN:  GPIO 32

Trigger:   GPIO 4, active low
```

## Streaming Format

The sketch writes binary frames to serial at 3000000 baud by default:

```text
magic      4 bytes: "M4CH"
seq        uint32 little endian
frames     uint16 little endian, number of samples per channel
reserved   uint16 little endian
payload    int32 little endian interleaved 4-channel samples
```

At 16 kHz, 32-bit, 4-channel audio is about 2.048 Mbit/s before packet overhead.
That is near the practical edge of USB serial reliability, so treat serial as a
prototype/debug transport. For short captures, 3 Mbaud often works on ESP32 USB
serial bridges, but dropped packets are possible. For longer captures, prefer
WiFi UDP/TCP streaming or SD-card logging.

Verify channel order with a tap test before collecting real data. I2S slot order
and the INMP441 L/R pin mapping can be easy to reverse in wiring or host decode.

## Trigger Hook

`captureEnabled()` currently supports either always-on capture or an active-low
button trigger. Replace this with a privacy-aware trigger policy before field
testing.
