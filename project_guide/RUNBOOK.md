# Runbook

This file gives exact commands for the current tested workflow.

## 1. Hardware Wiring

Two INMP441 microphones on one ESP32-S3 I2S bus:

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

Tested serial port:

```text
COM5(USB-Enhanced-SERIAL CH343)
```

Use `COM5` unless Windows assigns a different port.

## 2. Upload ESP32-S3 Firmware

Open this folder in VS Code:

```text
C:\Users\ppochiraju2024\Documents\Launchcloude\firmware\esp32_s3_two_mic_i2s_test
```

Use PlatformIO:

```text
PlatformIO sidebar
-> esp32-s3-devkitc-1
-> General
-> Upload
```

Make sure the firmware has:

```cpp
static constexpr uint32_t SERIAL_BAUD = 921600;
static constexpr bool PRINT_READABLE_LEVELS = false;
```

Make sure `platformio.ini` has:

```ini
ARDUINO_USB_CDC_ON_BOOT=0
```

After upload, press the ESP32-S3 reset button once.

## 3. Install Python Dependencies

```powershell
cd C:\Users\ppochiraju2024\Documents\Launchcloude\dsp
python -m pip install -r requirements.txt
```

## 4. Confirm Serial Bytes

```powershell
python -m voice_array.sniff_serial --port COM5 --baud 921600 --seconds 5
```

Good result:

```text
raw_bytes > 0
```

For real audio recording, the next command is better because it decodes packets.

## 5. Record A WAV

```powershell
python -m voice_array.record_serial fresh_test.wav --port COM5 --seconds 5 --channels 2 --raw-bin fresh_test.bin
```

Good result from the successful run:

```text
raw_bytes=548864
decoded_packets=529
missing_sequence_jumps=0
packet_status_counts={0: 529}
wrote fresh_test.wav samples=67712 channels=2
```

Meaning:

- serial port is correct
- ESP32 is sending `M2CH` packets
- packets decode correctly
- no packet sequence jumps were detected
- I2S read status is good
- WAV has real samples

## 6. Analyze Left/Right Delay

```powershell
python -m voice_array.analyze_two_mic fresh_test.wav --mic-spacing-m 0.06
```

This estimates which mic heard the sound first.

With two mics, this is only left/right direction, not full 2D direction.

## 7. Transcribe Existing WAV With Deepgram

Set the API key:

```powershell
$env:DEEPGRAM_API_KEY="your-deepgram-api-key"
```

Transcribe:

```powershell
python -m voice_array.transcribe_deepgram fresh_test.wav --output-text transcript.txt --output-json deepgram_response.json
```

Medical/EMS keyterms are enabled by default.

## 8. Record Then Transcribe

```powershell
python -m voice_array.capture_transcribe --port COM5 --seconds 10 --channels 2 --wav capture.wav --output-text transcript.txt
```

This does:

```text
ESP32 serial audio -> WAV -> Deepgram -> transcript.txt
```

## 9. Live Deepgram Transcription

```powershell
python -m voice_array.live_deepgram_serial --port COM5 --seconds 30 --output-text live_transcript.txt
```

Successful live result already observed:

```text
[INTERIM] So today, we're going to speak about
[FINAL] So today, we're going to speak about the process
sent_audio_packets=429
```

Continuous mode:

```powershell
python -m voice_array.live_deepgram_serial --port COM5 --seconds 0 --output-text live_transcript.txt
```

Stop with `Ctrl+C`.

## 10. Run Tests

```powershell
cd C:\Users\ppochiraju2024\Documents\Launchcloude\dsp
python -m pytest
```

If `pytest` is unavailable, install requirements first.

