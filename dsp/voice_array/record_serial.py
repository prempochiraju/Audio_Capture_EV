from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from .serial_packets import decode_packets, packet_status_counts


def normalize_int32_audio(audio: np.ndarray) -> np.ndarray:
    audio = audio.astype(np.float64)
    if audio.size == 0:
        return np.empty(audio.shape, dtype=np.int16)
    audio = audio / float(2**31)
    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / max(peak, 1.0)
    return np.int16(np.clip(audio, -1.0, 1.0) * 32767)


def record_to_wav(
    output_wav: Path,
    port: str = "COM4",
    baud: int = 921600,
    seconds: float = 5.0,
    sample_rate: int = 16000,
    channels: int = 2,
    startup_wait_s: float = 2.5,
    raw_bin: Path | None = None,
) -> tuple[np.ndarray, list[int], int, dict[int, int]]:
    try:
        import serial
        from serial.tools import list_ports
    except ImportError as exc:
        raise SystemExit("Install pyserial first: python -m pip install pyserial") from exc

    ports = list(list_ports.comports())
    if ports:
        print("available_ports=" + ", ".join(f"{serial_port.device}({serial_port.description})" for serial_port in ports))
    else:
        print("available_ports=none")
    print(f"opening port={port} baud={baud} startup_wait_s={startup_wait_s}")

    raw = bytearray()
    with serial.Serial(port, baud, timeout=0.2, dsrdtr=False, rtscts=False) as ser:
        ser.dtr = False
        ser.rts = False
        time.sleep(startup_wait_s)
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            raw.extend(ser.read(8192))

    if raw_bin is not None:
        raw_bin.write_bytes(raw)

    audio, sequences = decode_packets(bytes(raw), channels=channels)
    statuses = packet_status_counts(bytes(raw), channels=channels)
    wavfile.write(output_wav, sample_rate, normalize_int32_audio(audio))
    return audio, sequences, len(raw), statuses


def main() -> None:
    parser = argparse.ArgumentParser(description="Record ESP32 serial M2CH/M4CH audio to WAV.")
    parser.add_argument("output_wav", type=Path)
    parser.add_argument("--port", default="COM4")
    parser.add_argument("--baud", type=int, default=921600)
    parser.add_argument("--seconds", type=float, default=5.0)
    parser.add_argument("--sample-rate", type=int, default=16000)
    parser.add_argument("--channels", type=int, choices=(2, 4), default=2)
    parser.add_argument("--startup-wait-s", type=float, default=2.5)
    parser.add_argument("--raw-bin", type=Path)
    args = parser.parse_args()

    audio, sequences, raw_bytes, statuses = record_to_wav(
        output_wav=args.output_wav,
        port=args.port,
        baud=args.baud,
        seconds=args.seconds,
        sample_rate=args.sample_rate,
        channels=args.channels,
        startup_wait_s=args.startup_wait_s,
        raw_bin=args.raw_bin,
    )
    missing = sum(
        1
        for previous, current in zip(sequences, sequences[1:])
        if ((previous + 1) & 0xFFFFFFFF) != current
    )
    print(f"raw_bytes={raw_bytes} decoded_packets={len(sequences)} missing_sequence_jumps={missing}")
    print(f"packet_status_counts={statuses}")
    print(f"wrote {args.output_wav} samples={audio.shape[0]} channels={audio.shape[1]}")


if __name__ == "__main__":
    main()
