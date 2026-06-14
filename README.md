# Ambulance Voice Capture Prototype
<img width="1024" height="768" alt="WhatsApp Image 2026-06-14 at 7 02 27 PM" src="https://github.com/user-attachments/assets/334868db-1259-4b5b-8468-e5841f14120d" />

This repository contains the first two stages of a voice-to-database patient data
capture pipeline:

1. ESP32-based four-microphone capture
2. Python DSP prototyping for synchronization, delay estimation, DOA estimation,
   beamforming, and noise reduction

Downstream services such as Deepgram transcription, the PII Vault API, and the
EventHorizon dashboard are intentionally out of scope for this prototype.

## What Works Now

- Two INMP441 microphones have been tested on an ESP32-S3 using one I2S bus.
- The firmware can print readable left/right mic levels for wiring tests.
- The firmware can stream binary stereo audio packets over serial.
- Python can record the serial stream into a stereo WAV file.
- Python can estimate which of the two microphones heard a sound first.
- The DSP package also contains the planned four-channel pipeline for square or
  cross microphone layouts.

For a detailed build log and algorithm explanation, see
[`docs/IMPLEMENTATION.md`](docs/IMPLEMENTATION.md).

## Repository Layout

```text
docs/
  IMPLEMENTATION.md
firmware/
  esp32_s3_two_mic_i2s_test/
    platformio.ini
    src/main.cpp
    README.md
  esp32_i2s_mic_array_arduino/
    esp32_i2s_mic_array_arduino.ino
    README.md
dsp/
  README.md
  requirements.txt
  voice_array/
    __init__.py
    beamforming.py
    cli.py
    doa.py
    gcc_phat.py
    geometry.py
    io.py
    noise_reduction.py
    pipeline.py
    record_serial.py
    serial_packets.py
    sync.py
  tests/
    test_gcc_phat.py
    test_pipeline_synthetic.py
```

## Hardware Assumptions

- Tested board: ESP32-S3-DevKitC-1
- Earlier four-mic sketch target: ESP32 DevKit V1
- Microphones: 4x INMP441 digital I2S microphones
- Layout: cross/plus array or square breadboard prototype
- Cross coordinate convention:
  - `+x`: right microphone
  - `-x`: left microphone
  - `+y`: front microphone
  - `-y`: rear microphone
  - `z`: ignored for the first 2D DOA prototype
- Square channel convention:
  - channel 0: `front_left`
  - channel 1: `front_right`
  - channel 2: `rear_left`
  - channel 3: `rear_right`

The DSP code defaults to a 60 mm spacing. For square layout this is the side
length; for cross layout this is the distance between opposite microphones.
Replace this with measured dimensions before treating DOA output as meaningful.

## Important ESP32/I2S Design Note

ESP32 boards expose I2S through assignable GPIO pins. A standard INMP441 produces one
mono channel on either the left or right I2S slot, selected by the L/R pin. That
means one I2S bus can practically carry two INMP441 microphones that share BCLK
and WS, with one mic assigned left and one assigned right.

For four INMP441 microphones, this prototype uses both ESP32 I2S peripherals:

- For cross layout, I2S0 can capture the x-axis pair and I2S1 can capture the
  y-axis pair
- For square layout, I2S0 can capture the front pair and I2S1 can capture the
  rear pair

This gives two synchronized stereo pairs, but the two I2S peripherals still need
software alignment during DSP. The Python pipeline includes a synchronization
stage for this reason.

If future hardware requires stronger sample-level synchronization, consider:

- An audio ADC/codec or TDM-capable microphone/interface designed for 4+ channels
- A microcontroller with a multichannel audio interface
- An external clocking strategy and timestamping discipline

## DSP Pipeline

The default prototype pipeline is:

1. Load 4-channel WAV input
2. Synchronize channels by cross-correlation against a reference channel
3. Estimate pairwise delays with GCC-PHAT
4. Estimate 2D DOA from pairwise delay estimates and the configured geometry
5. Delay-and-sum beamform toward the estimated DOA
6. Apply basic spectral-subtraction noise reduction
7. Write enhanced mono WAV output

The code is intentionally modular so GCC-PHAT can be swapped with SRP-PHAT or a
more robust estimator after real ambulance recordings are available.

## Two-Mic Recording Quick Start

Open the PlatformIO project:

```text
firmware/esp32_s3_two_mic_i2s_test
```

Wire the two microphones:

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

Upload with PlatformIO, close the serial monitor, then record:

```powershell
cd dsp
python -m pip install -r requirements.txt
python -m voice_array.record_serial two_mic.wav --port COM4 --seconds 5 --channels 2
python -m voice_array.analyze_two_mic two_mic.wav --mic-spacing-m 0.06
```

## Known Open Problems

- GCC-PHAT can degrade in small, hard-walled spaces such as ambulance interiors
  because reflections and close-range reverberation create ambiguous peaks.
- The DSP has not been validated against real ambulance acoustic conditions:
  engine noise, road vibration, sirens, multiple talkers, and radio chatter.
- Recording trigger logic is not defined. Firmware currently exposes a simple
  always-on/button-trigger hook, but production use should avoid continuous
  recording without a privacy-aware trigger policy.
- The ESP32 two-I2S approach is a prototype compromise. It should be validated
  with real timing measurements before relying on DOA estimates.

## Quick Start

Install Python dependencies:

```powershell
cd dsp
python -m pip install -r requirements.txt
```

Run tests:

```powershell
cd dsp
python -m pytest
```

Process a four-channel WAV:

```powershell
cd dsp
python -m voice_array.cli input_4ch.wav enhanced.wav --geometry square --mic-spacing-m 0.06
```
