from __future__ import annotations

import argparse
import struct
from pathlib import Path

import numpy as np
from scipy.io import wavfile


MAGIC_4CH = b"M4CH"
MAGIC_2CH = b"M2CH"
HEADER = struct.Struct("<4sIHH")


def decode_packets(raw: bytes, channels: int = 4) -> tuple[np.ndarray, list[int]]:
    """Decode firmware M2CH/M4CH packets into int32 audio."""

    expected_magic = MAGIC_2CH if channels == 2 else MAGIC_4CH
    offset = 0
    chunks: list[np.ndarray] = []
    sequences: list[int] = []
    while offset + HEADER.size <= len(raw):
        magic, seq, frames, _reserved = HEADER.unpack_from(raw, offset)
        offset += HEADER.size
        if magic != expected_magic:
            next_magic = raw.find(expected_magic, max(0, offset - HEADER.size + 1))
            if next_magic < 0:
                break
            offset = next_magic
            continue

        payload_bytes = frames * channels * np.dtype("<i4").itemsize
        if offset + payload_bytes > len(raw):
            break
        packet = np.frombuffer(raw, dtype="<i4", count=frames * channels, offset=offset)
        chunks.append(packet.reshape(frames, channels).copy())
        sequences.append(seq)
        offset += payload_bytes

    if not chunks:
        return np.empty((0, channels), dtype=np.int32), sequences
    return np.vstack(chunks), sequences


def packet_status_counts(raw: bytes, channels: int = 4) -> dict[int, int]:
    expected_magic = MAGIC_2CH if channels == 2 else MAGIC_4CH
    offset = 0
    counts: dict[int, int] = {}
    while offset + HEADER.size <= len(raw):
        magic, _seq, frames, status = HEADER.unpack_from(raw, offset)
        offset += HEADER.size
        if magic != expected_magic:
            next_magic = raw.find(expected_magic, max(0, offset - HEADER.size + 1))
            if next_magic < 0:
                break
            offset = next_magic
            continue

        payload_bytes = frames * channels * np.dtype("<i4").itemsize
        if offset + payload_bytes > len(raw):
            break
        counts[status] = counts.get(status, 0) + 1
        offset += payload_bytes
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Decode ESP32 M2CH/M4CH packets into a WAV file.")
    parser.add_argument("input_bin", type=Path)
    parser.add_argument("output_wav", type=Path)
    parser.add_argument("--channels", type=int, choices=(2, 4), default=4)
    parser.add_argument("--sample-rate", type=int, default=16000)
    args = parser.parse_args()

    audio, sequences = decode_packets(args.input_bin.read_bytes(), channels=args.channels)
    wavfile.write(args.output_wav, args.sample_rate, audio)
    if sequences:
        missing = sum(
            1
            for previous, current in zip(sequences, sequences[1:])
            if ((previous + 1) & 0xFFFFFFFF) != current
        )
        print(f"decoded_packets={len(sequences)} missing_sequence_jumps={missing}")
    print(f"samples={audio.shape[0]} channels={audio.shape[1]}")


if __name__ == "__main__":
    main()
