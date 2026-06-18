# Results

This file records the working results observed during development.

## Hardware Capture

Tested board:

```text
ESP32-S3-DevKitC-1
```

Tested microphones:

```text
2x INMP441 I2S microphones
```

Working wiring:

```text
Mic 1 and Mic 2 share SCK, WS, and SD.
Mic 1 L/R -> GND
Mic 2 L/R -> 3V3
```

Working serial port:

```text
COM5(USB-Enhanced-SERIAL CH343)
```

Important fix:

```ini
ARDUINO_USB_CDC_ON_BOOT=0
```

This made Arduino `Serial` use the CH343 UART bridge.

## Successful WAV Recording

Command:

```powershell
python -m voice_array.record_serial fresh_test.wav --port COM5 --seconds 5 --channels 2 --raw-bin fresh_test.bin
```

Observed output:

```text
available_ports=COM1(Communications Port (COM1)), COM5(USB-Enhanced-SERIAL CH343 (COM5))
opening port=COM5 baud=921600 startup_wait_s=2.5
raw_bytes=548864 decoded_packets=529 missing_sequence_jumps=0
packet_status_counts={0: 529}
wrote fresh_test.wav samples=67712 channels=2
```

Interpretation:

- `raw_bytes=548864`: serial stream is active
- `decoded_packets=529`: host decoded valid `M2CH` packets
- `missing_sequence_jumps=0`: no detected packet drops
- `packet_status_counts={0: 529}`: all firmware I2S reads succeeded
- `samples=67712 channels=2`: WAV contains stereo audio

## Successful Live Deepgram Transcription

Command:

```powershell
python -m voice_array.live_deepgram_serial --port COM5 --seconds 30 --output-text live_transcript.txt
```

Observed output:

```text
[INTERIM] What's that, sir?
[INTERIM] For. So today,
[INTERIM] So today, we're going to speak about
[FINAL] So today, we're going to speak about the process
sent_audio_packets=429
```

Interpretation:

```text
ESP32 mic audio -> serial M2CH packets -> Python -> Deepgram live WebSocket -> transcript text
```

This proves the live path works.

## Medical Keyterm Prompting

Medical/EMS keyterm prompting was added for Deepgram Nova-3.

Default keyterms include:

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
tachycardia
bradycardia
```

This improves recognition of EMS and clinical jargon, but it does not make the
system medically certified.

## Known Failed Captures

Several earlier WAV files were only 44 bytes. A 44-byte WAV is just a header and
contains no audio.

Cause:

- wrong COM port
- wrong `Serial` route on ESP32-S3
- Python reading COM5 while firmware `Serial` was routed to native USB CDC

Fix:

```ini
ARDUINO_USB_CDC_ON_BOOT=0
```

Then use:

```text
COM5
```

## Test Status

Python smoke tests passed after the latest changes:

```text
GCC-PHAT synthetic delay test
four-channel synthetic pipeline test
live script syntax/import checks
```

