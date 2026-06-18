# ESP32-S3 INMP441 I2S Protocol Validation

## Hard Limit

ESP32-S3 has two I2S peripherals, `I2S0` and `I2S1`. It cannot run three
independent standard I2S buses. Therefore, a design with three I2S buses and two
INMP441 microphones per bus is not valid on ESP32-S3.

For three standard I2S stereo buses, use a different part, such as an MCU with
three audio serial ports, a TDM audio interface with TDM-capable microphones, or
an external multichannel audio ADC/interface.

## Maximum INMP441 Count

With standard INMP441 microphones and the `L/R` slot trick:

- one I2S standard bus supports two INMP441 microphones
- ESP32-S3 has two I2S standard buses
- practical maximum is four INMP441 microphones

For no clock drift between microphones:

- two microphones on one bus are clock-locked because they share BCLK and WS
- four microphones can be made clock-locked only if both stereo pairs are driven
  from the same physical BCLK/WS clocking strategy
- two independently configured I2S controllers can have a fixed offset and may
  drift relative to each other, even if nominal sample rates match

## DMA Buffer Sizing

For standard I2S DMA, Espressif defines one DMA buffer as:

```text
dma_buffer_size = dma_frame_num * slot_num * slot_bit_width / 8
```

For INMP441 stereo capture with 32-bit slots:

```text
bytes_per_bus_per_second = sample_rate * 2 slots * 4 bytes
```

At 16 kHz:

```text
one stereo bus  = 16000 * 2 * 4 = 128000 bytes/s
two stereo buses = 256000 bytes/s
three stereo buses, hypothetical only = 384000 bytes/s
```

A safe starting point per bus:

```text
dma_buf_len = 128 or 256 frames
dma_buf_count = 8
```

At 16 kHz stereo 32-bit:

```text
128 frames * 2 * 4 * 8 = 8192 bytes per bus  = about 64 ms buffered
256 frames * 2 * 4 * 8 = 16384 bytes per bus = about 128 ms buffered
```

Use larger buffers if the task doing serial/WiFi/SD output can block for longer.
Use shorter buffers only when the reader task is pinned/prioritized and proven
not to starve.

## Why 2 Mics Work But 4 Or 6 Fail

Common causes:

- ESP32-S3 only has two I2S peripherals, not three.
- Serial bandwidth is too low for raw multichannel real-time streaming.
- Independent I2S controllers are not sample-synchronous.
- DMA buffers are too small for the worst-case output latency.
- The second bus was never started or is using wrong pins.
- GPIO choices conflict with boot, USB, flash/PSRAM, or board peripherals.
- Both microphones on one bus have the same `L/R` value.
- A shared `SD` line is not actually connected to both microphones.
- A microphone breakout does not tri-state the data output as expected.
- 5 V was used on an INMP441 module that expects 3.3 V logic/power.
- Long breadboard wires create clock/data integrity problems.

## If One Mic On A Shared Bus Goes Silent

Likely causes:

- silent mic has no 3.3 V or ground
- `L/R` pin is floating or tied to the wrong rail
- both mics are configured for the same slot
- `SD` is not connected to the shared data line
- `SCK` or `WS` is not actually shared
- the mic module is damaged
- the host code is reading only one slot
- left/right slot interpretation is reversed

## Unique Audio Verification

To prove channels are unique:

1. Run the protocol verification firmware.
2. Capture with `protocol_verify_capture.py`.
3. Tap only one microphone at a time.
4. Confirm only one channel's RMS jumps.
5. Check duplicate correlation warnings.

If two channels are nearly perfectly correlated while both have nonzero signal,
they are probably duplicated in wiring or software.

## Minimal Reproducible Protocol Test

Use:

```text
firmware/esp32_s3_i2s_protocol_verify
```

This test outputs binary packetized PCM only. It is intentionally separate from
the prototype capture/transcription path.

Host command:

```powershell
cd dsp
python -m voice_array.protocol_verify_capture verify.bin --port COM4 --seconds 5
```

