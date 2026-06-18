# DSP Prototype

This package implements a testable Python DSP pipeline for four-channel
cross-array audio captured from INMP441 microphones.

## Install

```powershell
python -m pip install -r requirements.txt
```

## Run

```powershell
python -m voice_array.cli input_4ch.wav enhanced.wav --geometry square --mic-spacing-m 0.06
```

For square layout, the input WAV must have four channels ordered as:

```text
front_left, front_right, rear_left, rear_right
```

For the original cross layout, use `--geometry cross` and channel order
`x_negative, x_positive, y_negative, y_positive`.

## Pipeline Stages

- `sync.py`: aligns channels against a reference channel with cross-correlation
- `gcc_phat.py`: estimates pairwise delays with GCC-PHAT
- `doa.py`: estimates 2D direction of arrival from opposite-axis delays
- `beamforming.py`: delay-and-sum beamforming for a target direction
- `noise_reduction.py`: simple spectral subtraction
- `pipeline.py`: orchestrates the full process

## Geometry

The code supports a square layout, which is easier on a breadboard:

```text
front_left -------- front_right
    |                    |
    |                    |
rear_left  -------- rear_right
```

Use the measured center-to-center side length as `--mic-spacing-m`.

The original geometry option is a plus/cross shape:

```text
           y_positive/front
                  |
                  |
x_negative -------+------- x_positive
                  |
                  |
           y_negative/rear
```

The default `--mic-spacing-m 0.06` means 60 mm. For square layout that is the
side length; for cross layout it is each opposite pair distance. Replace this
value with the measured center-to-center distance from your actual mic layout.

## Swapping Algorithms

The first implementation uses GCC-PHAT because it is compact and easy to test.
In an ambulance, reflections and short source distances may make GCC-PHAT
unstable. The API keeps delay estimation separate from DOA and beamforming so
SRP-PHAT, MUSIC, learned denoisers, or confidence scoring can be added without
rewriting the full pipeline.

## Serial Packet Decode

The firmware emits `M4CH` binary packets. To convert a saved packet stream into a
four-channel WAV:

```powershell
python -m voice_array.serial_packets capture.bin capture.wav --sample-rate 16000
```

For live serial capture, use any terminal or recorder that can save raw bytes
from the ESP32 serial port. A dedicated pyserial recorder can be added later if
serial proves to be the chosen transport; WiFi or SD-card capture may be more
reliable for longer sessions.

For the two-mic ESP32-S3 test firmware, record directly from serial:

```powershell
python -m voice_array.record_serial two_mic.wav --port COM4 --seconds 5 --channels 2
```

Then estimate which mic heard the sound first:

```powershell
python -m voice_array.analyze_two_mic two_mic.wav --mic-spacing-m 0.06
```

## Deepgram Speech-To-Text

Set your API key:

```powershell
$env:DEEPGRAM_API_KEY="your-deepgram-api-key"
```

Transcribe an existing WAV:

```powershell
python -m voice_array.transcribe_deepgram two_mic.wav --output-text transcript.txt --output-json deepgram_response.json
```

Record from the ESP32 and transcribe in one command:

```powershell
python -m voice_array.capture_transcribe --port COM4 --seconds 10 --channels 2 --wav capture.wav --output-text transcript.txt
```

The Deepgram request uses the prerecorded audio REST API with `model=nova-3`,
`smart_format=true`, and `Content-Type: audio/wav`.

Medical/EMS keyterm prompting is enabled by default for Deepgram Nova-3. Add
more terms with:

```powershell
python -m voice_array.transcribe_deepgram two_mic.wav --keyterm "atrial fibrillation"
```

Or use a file with one keyterm per line:

```powershell
python -m voice_array.transcribe_deepgram two_mic.wav --keyterms-file medical_keyterms.txt
```

Disable the default list with `--no-medical-keyterms`.

### Live Streaming

The live path streams ESP32 `M2CH` packets directly to Deepgram as mono
`linear16` audio. The two mic channels are averaged before streaming.

```powershell
$env:DEEPGRAM_API_KEY="your-deepgram-api-key"
python -m voice_array.live_deepgram_serial --port COM4 --seconds 30 --output-text live_transcript.txt
```

Use `--seconds 0` to stream until `Ctrl+C`.
