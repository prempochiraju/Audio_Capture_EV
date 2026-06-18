# Algorithms And Processing

## I2S Capture

The INMP441 is a digital I2S microphone. It outputs mono audio into either the
left or right slot of an I2S stereo frame.

Two microphones can share one I2S bus:

```text
Mic 1 L/R -> GND  -> one stereo slot
Mic 2 L/R -> 3V3  -> the other stereo slot
```

Both microphones share:

```text
SCK/BCLK
WS/LRCLK
SD
GND
3V3
```

## Serial Packet Format

The two-mic firmware writes binary `M2CH` packets:

```text
magic    4 bytes: "M2CH"
seq      uint32 little endian
frames   uint16 little endian
status   uint16 little endian
payload  int32 little endian stereo samples
```

Status:

```text
0 = I2S read OK
1 = I2S read failed, payload is zero-filled
```

The host script checks:

- raw bytes received
- decoded packet count
- missing sequence jumps
- status values

## Two-Mic Delay Estimation

File:

```text
dsp/voice_array/analyze_two_mic.py
```

It uses GCC-PHAT to estimate which mic received sound first.

With two mics, the result is only:

```text
closer to left mic
closer to right mic
center/unclear
```

## GCC-PHAT

File:

```text
dsp/voice_array/gcc_phat.py
```

GCC-PHAT means Generalized Cross-Correlation with Phase Transform.

It works by:

1. converting two mic signals to the frequency domain
2. computing cross-power between them
3. normalizing magnitude so phase dominates
4. transforming back to find the strongest delay peak

The delay peak estimates time difference of arrival between microphones.

Limitation:

```text
Ambulances are noisy and reflective. GCC-PHAT can become unreliable with
reverberation, sirens, engine noise, and multiple talkers.
```

## Four-Channel DSP Pipeline

File:

```text
dsp/voice_array/pipeline.py
```

The prototype four-channel pipeline:

```text
4-channel WAV
-> channel synchronization
-> pairwise GCC-PHAT delays
-> 2D direction of arrival
-> delay-and-sum beamforming
-> spectral subtraction noise reduction
-> enhanced mono WAV
```

## Direction Of Arrival

File:

```text
dsp/voice_array/doa.py
```

The code uses known microphone positions and pairwise delay estimates to solve a
simple far-field 2D direction estimate.

Supported geometry:

```text
cross
square
```

Square layout:

```text
front_left -------- front_right
    |                    |
    |                    |
rear_left  -------- rear_right
```

## Beamforming

File:

```text
dsp/voice_array/beamforming.py
```

The prototype uses delay-and-sum beamforming:

1. estimate source direction
2. delay channels so the target direction lines up
3. average channels

This strengthens audio from the target direction.

## Noise Reduction

File:

```text
dsp/voice_array/noise_reduction.py
```

The prototype uses spectral subtraction:

1. estimate noise from the beginning of the recording
2. subtract that spectrum from later frames
3. reconstruct audio

This is simple and useful for early testing, but not enough for production
ambulance audio.

## Deepgram Transcription

Files:

```text
dsp/voice_array/transcribe_deepgram.py
dsp/voice_array/capture_transcribe.py
dsp/voice_array/live_deepgram_serial.py
```

Two modes:

```text
prerecorded WAV -> Deepgram REST API
live serial stream -> Deepgram WebSocket API
```

Live mode converts the two-channel ESP32 audio to mono `linear16` before sending
it to Deepgram.

## Medical Keyterms

Files:

```text
dsp/voice_array/medical_keyterms.py
dsp/medical_keyterms.txt
```

Deepgram Nova-3 uses keyterm prompting:

```text
keyterm=epinephrine
keyterm=Glasgow Coma Scale
keyterm=SpO2
```

This helps recognition of EMS and clinical vocabulary.

