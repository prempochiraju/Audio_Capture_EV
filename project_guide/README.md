# Project Guide

This folder explains the project in a GitHub-friendly way. Start here if you are
new to the repository.

## Reading Order

1. [`STRUCTURE.md`](STRUCTURE.md) - what every folder and important file does
2. [`RUNBOOK.md`](RUNBOOK.md) - exact commands to upload firmware, record audio,
   transcribe WAV files, and run live transcription
3. [`RESULTS.md`](RESULTS.md) - what has been tested successfully so far
4. [`ALGORITHMS.md`](ALGORITHMS.md) - DSP and Deepgram transcription methods
5. [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) - common failures and fixes

## Current Working Path

The currently working hardware/software path is:

```text
2x INMP441 microphones
-> ESP32-S3 I2S stereo capture
-> binary serial M2CH packets over COM5 at 921600 baud
-> Python packet decoder
-> WAV recording
-> Deepgram prerecorded transcription or live streaming transcription
-> transcript text file
```

## Current Status

Working:

- two-mic INMP441 capture on ESP32-S3
- serial packet recording to WAV
- Deepgram transcription of existing WAV files
- live Deepgram transcription from ESP32 serial stream
- medical/EMS keyterm prompting for Deepgram Nova-3
- two-mic delay analysis
- four-channel DSP prototype code for future square/cross arrays

Not complete yet:

- real four-mic synchronized ESP32-S3 capture validation
- field testing in ambulance-like noise
- production privacy trigger logic
- medical-grade transcription validation

