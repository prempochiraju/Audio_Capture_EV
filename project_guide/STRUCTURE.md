# Repository Structure

```text
Audio_Capture_EV/
  README.md
  .gitignore
  .env.example
  docs/
  dsp/
  firmware/
  project_guide/
```

## Top Level

### `README.md`

Main GitHub README. It explains the project goal, current working status, quick
start commands, hardware wiring, Deepgram transcription, and known limitations.

### `.env.example`

Template for environment variables:

```text
DEEPGRAM_API_KEY=put-your-deepgram-api-key-here
```

Do not commit a real Deepgram API key.

### `.gitignore`

Keeps generated files out of Git:

- WAV recordings
- raw binary captures
- PlatformIO build output
- VS Code local settings
- transcript output files

## `firmware/`

Firmware for ESP32 capture tests.

### `firmware/esp32_s3_two_mic_i2s_test/`

This is the currently working PlatformIO project.

Important files:

```text
platformio.ini
src/main.cpp
README.md
```

Purpose:

- captures two INMP441 microphones on one ESP32-S3 I2S bus
- sends binary stereo `M2CH` packets over serial
- supports readable `L=... R=...` debug mode if enabled in code

Current working configuration:

```cpp
SERIAL_BAUD = 921600
PRINT_READABLE_LEVELS = false
```

Important PlatformIO setting:

```ini
ARDUINO_USB_CDC_ON_BOOT=0
```

This routes `Serial` to the CH343 UART bridge, which appears as `COM5` on the
tested machine.

### `firmware/esp32_s3_i2s_protocol_verify/`

Minimal protocol verification project.

Purpose:

- prove raw I2S protocol capture only
- use ESP32-S3 `I2S0` and `I2S1`
- output raw PCM packets only
- no DSP, no Deepgram, no prototype logic

This project documents the important ESP32-S3 limitation:

```text
ESP32-S3 has 2 I2S peripherals, not 3.
```

So normal INMP441 capture supports up to four mics using two stereo buses.

### `firmware/esp32_i2s_mic_array_arduino/`

Earlier four-mic Arduino sketch for an original ESP32 DevKit V1 style setup.
Keep this as reference, but the actively tested board is ESP32-S3.

## `dsp/`

Python code for recording, decoding, analysis, DSP, and transcription.

### `dsp/requirements.txt`

Python dependencies:

```text
numpy
scipy
pytest
pyserial
requests
websockets
```

### `dsp/medical_keyterms.txt`

Editable list of medical/EMS Deepgram keyterms.

### `dsp/voice_array/`

Python package.

Important files:

```text
record_serial.py
serial_packets.py
transcribe_deepgram.py
capture_transcribe.py
live_deepgram_serial.py
medical_keyterms.py
analyze_two_mic.py
protocol_verify_capture.py
sniff_serial.py
```

DSP files:

```text
sync.py
gcc_phat.py
doa.py
beamforming.py
noise_reduction.py
pipeline.py
geometry.py
cli.py
io.py
```

### `dsp/tests/`

Basic synthetic tests:

- GCC-PHAT integer delay test
- full four-channel synthetic pipeline smoke test

## `docs/`

Long-form documentation.

```text
IMPLEMENTATION.md
I2S_PROTOCOL_VALIDATION.md
```

## `project_guide/`

GitHub/project explanation folder. This is the best place for collaborators to
understand what was done and how to run it.

