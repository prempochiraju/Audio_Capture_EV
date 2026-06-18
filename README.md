# Audio Capture EV

<img width="1024" height="768" alt="WhatsApp Image 2026-06-14 at 7 02 27 PM" src="https://github.com/user-attachments/assets/334868db-1259-4b5b-8468-e5841f14120d" />

ESP32-S3 microphone capture and Deepgram transcription prototype for an
ambulance-style voice capture pipeline.

The current working system is:

```text
2x INMP441 microphones
-> ESP32-S3 I2S capture
-> binary serial audio packets
-> Python WAV recorder
-> Deepgram transcription
-> transcript.txt
```

The repository also contains DSP prototype code for future four-microphone
direction finding, beamforming, and noise reduction.

## Quick Links

- [`project_guide/`](project_guide/) - best starting point for understanding the project
- [`project_guide/RUNBOOK.md`](project_guide/RUNBOOK.md) - exact commands to run and test
- [`project_guide/RESULTS.md`](project_guide/RESULTS.md) - successful test results
- [`project_guide/ALGORITHMS.md`](project_guide/ALGORITHMS.md) - algorithms used
- [`project_guide/TROUBLESHOOTING.md`](project_guide/TROUBLESHOOTING.md) - common failures and fixes
- [`docs/I2S_PROTOCOL_VALIDATION.md`](docs/I2S_PROTOCOL_VALIDATION.md) - ESP32-S3 I2S limitations
- [`docs/IMPLEMENTATION.md`](docs/IMPLEMENTATION.md) - detailed implementation notes

## Current Status

Working now:

- ESP32-S3 captures two INMP441 microphones on one I2S bus
- Python records serial `M2CH` packets into a stereo WAV file
- Deepgram transcribes saved WAV files
- Deepgram live WebSocket transcription works from the ESP32 serial stream
- medical/EMS keyterm prompting is enabled for Deepgram Nova-3
- two-mic delay estimation works for left/right direction tests

Successful live transcription was observed:

```text
[INTERIM] So today, we're going to speak about
[FINAL] So today, we're going to speak about the process
sent_audio_packets=429
```

Successful audio packet recording was observed:

```text
raw_bytes=548864
decoded_packets=529
missing_sequence_jumps=0
packet_status_counts={0: 529}
wrote fresh_test.wav samples=67712 channels=2
```

## Hardware

Tested:

- ESP32-S3-DevKitC-1
- 2x INMP441 I2S microphones
- Windows host using `COM5(USB-Enhanced-SERIAL CH343)`

Two-mic wiring:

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

Important PlatformIO setting for the tested CH343 serial port:

```ini
ARDUINO_USB_CDC_ON_BOOT=0
```

## Repository Structure

```text
firmware/
  esp32_s3_two_mic_i2s_test/        # working two-mic PlatformIO firmware
  esp32_s3_i2s_protocol_verify/     # raw protocol verification firmware
  esp32_i2s_mic_array_arduino/      # earlier ESP32 four-mic reference sketch

dsp/
  voice_array/                      # Python package
  tests/                            # synthetic DSP tests
  requirements.txt
  medical_keyterms.txt

docs/
  IMPLEMENTATION.md
  I2S_PROTOCOL_VALIDATION.md

project_guide/
  README.md
  STRUCTURE.md
  RUNBOOK.md
  RESULTS.md
  ALGORITHMS.md
  TROUBLESHOOTING.md
```

## Run The Working Demo

Install dependencies:

```powershell
cd C:\Users\ppochiraju2024\Documents\Launchcloude\dsp
python -m pip install -r requirements.txt
```

Record audio:

```powershell
python -m voice_array.record_serial fresh_test.wav --port COM5 --seconds 5 --channels 2 --raw-bin fresh_test.bin
```

Set Deepgram API key:

```powershell
$env:DEEPGRAM_API_KEY="your-deepgram-api-key"
```

Transcribe existing WAV:

```powershell
python -m voice_array.transcribe_deepgram fresh_test.wav --output-text transcript.txt --output-json deepgram_response.json
```

Live transcription:

```powershell
python -m voice_array.live_deepgram_serial --port COM5 --seconds 30 --output-text live_transcript.txt
```

## Medical Keyterms

Deepgram Nova-3 keyterm prompting is enabled by default. The default medical/EMS
terms include:

```text
epinephrine
naloxone
albuterol
nitroglycerin
myocardial infarction
Glasgow Coma Scale
SpO2
oxygen saturation
stroke alert
altered mental status
```

Add a term:

```powershell
python -m voice_array.live_deepgram_serial --port COM5 --seconds 30 --keyterm "atrial fibrillation"
```

Use a file:

```powershell
python -m voice_array.live_deepgram_serial --port COM5 --seconds 30 --keyterms-file medical_keyterms.txt
```

## Algorithms Included

For two microphones:

- I2S stereo capture
- binary packet decoding
- WAV recording
- GCC-PHAT left/right delay analysis
- Deepgram prerecorded transcription
- Deepgram live streaming transcription

For future four-microphone work:

- channel synchronization
- GCC-PHAT delay estimation
- 2D direction of arrival
- delay-and-sum beamforming
- spectral subtraction noise reduction

## ESP32-S3 I2S Limit

ESP32-S3 has two I2S peripherals. With normal INMP441 microphones:

```text
2 microphones per I2S bus * 2 I2S buses = 4 microphones maximum
```

A six-microphone setup using three standard I2S buses is not valid on ESP32-S3.
Use TDM-capable hardware, a multichannel audio interface, or a different MCU for
that.

## Known Limitations

- The current hardware-validated setup is two microphones, not four.
- Two microphones provide only left/right direction, not full 2D DOA.
- Ambulance noise, sirens, road vibration, and multiple speakers have not been
  field-tested.
- Deepgram transcription is not medical certification; output must be validated
  before clinical use.
- Recording trigger/privacy logic is not production-ready.

