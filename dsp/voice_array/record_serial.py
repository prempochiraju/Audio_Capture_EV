from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from .serial_packets import decode_packets


def normalize_int32_audio(audio: np.ndarray) -> np.ndarray:
    audio = audio.astype(np.float64)
    if audio.size == 0:
        return np.empty(audio.shape, dtype=np.int16)
    audio = audio / float(2**31)
    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / max(peak, 1.0)
    return np.int16(np.clip(audio, -1.0, 1.0) * 32767)


def main() -> None:
    parser = argparse.ArgumentParser(description="Record ESP32 serial M2CH/M4CH audio to WAV.")
    parser.add_argument("output_wav", type=Path)
    parser.add_argument("--port", default="COM4")
    parser.add_argument("--baud", type=int, default=921600)
    parser.add_argument("--seconds", type=float, default=5.0)
    parser.add_argument("--sample-rate", type=int, default=16000)
    parser.add_argument("--channels", type=int, choices=(2, 4), default=2)
    args = parser.parse_args()

    try:
        import serial
    except ImportError as exc:
        raise SystemExit("Install pyserial first: python -m pip install pyserial") from exc

    raw = bytearray()
    with serial.Serial(args.port, args.baud, timeout=0.2) as ser:
        ser.reset_input_buffer()
        end = time.monotonic() + args.seconds
        while time.monotonic() < end:
            raw.extend(ser.read(8192))

    audio, sequences = decode_packets(bytes(raw), channels=args.channels)
    wavfile.write(args.output_wav, args.sample_rate, normalize_int32_audio(audio))
    missing = sum(
        1
        for previous, current in zip(sequences, sequences[1:])
        if ((previous + 1) & 0xFFFFFFFF) != current
    )
    print(f"raw_bytes={len(raw)} decoded_packets={len(sequences)} missing_sequence_jumps={missing}")
    print(f"wrote {args.output_wav} samples={audio.shape[0]} channels={audio.shape[1]}")


if __name__ == "__main__":
    main()
