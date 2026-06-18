from __future__ import annotations

import argparse
import struct
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np


MAGIC = b"PV4C"
HEADER = struct.Struct("<4sIHB BHH".replace(" ", ""))
CHANNEL_NAMES = ("bus0_left", "bus0_right", "bus1_left", "bus1_right")


@dataclass(frozen=True)
class ProtocolPacket:
    seq: int
    frames: int
    bus_count: int
    status: int
    bus0_bytes: int
    bus1_bytes: int
    audio: np.ndarray


def parse_packets(raw: bytes) -> list[ProtocolPacket]:
    packets: list[ProtocolPacket] = []
    offset = 0
    while offset + HEADER.size <= len(raw):
        magic, seq, frames, bus_count, status, bus0_bytes, bus1_bytes = HEADER.unpack_from(raw, offset)
        if magic != MAGIC:
            next_magic = raw.find(MAGIC, offset + 1)
            if next_magic < 0:
                break
            offset = next_magic
            continue

        offset += HEADER.size
        expected_bus_bytes = frames * 2 * np.dtype("<i4").itemsize
        payload_bytes = expected_bus_bytes * 2
        if offset + payload_bytes > len(raw):
            break

        payload = np.frombuffer(raw, dtype="<i4", count=frames * 4, offset=offset)
        bus0 = payload[: frames * 2].reshape(frames, 2)
        bus1 = payload[frames * 2 :].reshape(frames, 2)
        audio = np.column_stack((bus0[:, 0], bus0[:, 1], bus1[:, 0], bus1[:, 1])).copy()
        packets.append(
            ProtocolPacket(
                seq=seq,
                frames=frames,
                bus_count=bus_count,
                status=status,
                bus0_bytes=bus0_bytes,
                bus1_bytes=bus1_bytes,
                audio=audio,
            )
        )
        offset += payload_bytes
    return packets


def capture_serial(port: str, baud: int, seconds: float, startup_wait_s: float) -> bytes:
    try:
        import serial
        from serial.tools import list_ports
    except ImportError as exc:
        raise SystemExit("Install pyserial first: python -m pip install pyserial") from exc

    ports = list(list_ports.comports())
    print("available_ports=" + ", ".join(f"{p.device}({p.description})" for p in ports))
    raw = bytearray()
    with serial.Serial(port, baud, timeout=0.2, dsrdtr=False, rtscts=False) as ser:
        ser.dtr = False
        ser.rts = False
        ser.reset_input_buffer()
        time.sleep(startup_wait_s)
        ser.reset_input_buffer()
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            raw.extend(ser.read(65536))
    return bytes(raw)


def corrcoef_safe(a: np.ndarray, b: np.ndarray) -> float:
    if np.std(a) == 0 or np.std(b) == 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def report(packets: list[ProtocolPacket]) -> int:
    if not packets:
        print("FAIL: decoded_packets=0")
        return 1

    missing_seq = sum(
        1
        for previous, current in zip(packets, packets[1:])
        if ((previous.seq + 1) & 0xFFFFFFFF) != current.seq
    )
    bus0_failures = sum(1 for packet in packets if packet.status & 0x01)
    bus1_failures = sum(1 for packet in packets if packet.status & 0x02)
    audio = np.vstack([packet.audio for packet in packets]).astype(np.float64)
    rms = np.sqrt(np.mean(audio**2, axis=0))
    silent = rms < 1.0

    print(f"decoded_packets={len(packets)}")
    print(f"missing_sequence_jumps={missing_seq}")
    print(f"bus0_read_failures={bus0_failures}")
    print(f"bus1_read_failures={bus1_failures}")
    for name, value, is_silent in zip(CHANNEL_NAMES, rms, silent):
        print(f"{name}_rms={value:.2f} silent={bool(is_silent)}")

    duplicate_pairs: list[str] = []
    for i in range(audio.shape[1]):
        for j in range(i + 1, audio.shape[1]):
            corr = corrcoef_safe(audio[:, i], audio[:, j])
            if abs(corr) > 0.995 and rms[i] > 1.0 and rms[j] > 1.0:
                duplicate_pairs.append(f"{CHANNEL_NAMES[i]}~{CHANNEL_NAMES[j]} corr={corr:.4f}")
    for pair in duplicate_pairs:
        print(f"possible_duplicate={pair}")

    bus0_pass = missing_seq == 0 and bus0_failures == 0 and not silent[0] and not silent[1]
    bus1_pass = missing_seq == 0 and bus1_failures == 0 and not silent[2] and not silent[3]
    unique_pass = not duplicate_pairs
    print(f"bus0={'PASS' if bus0_pass else 'FAIL'}")
    print(f"bus1={'PASS' if bus1_pass else 'FAIL'}")
    print(f"unique_channels={'PASS' if unique_pass else 'FAIL'}")
    return 0 if bus0_pass and bus1_pass and unique_pass else 2


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture and validate ESP32-S3 I2S protocol verification packets.")
    parser.add_argument("raw_bin", type=Path)
    parser.add_argument("--port", default="COM4")
    parser.add_argument("--baud", type=int, default=3000000)
    parser.add_argument("--seconds", type=float, default=5.0)
    parser.add_argument("--startup-wait-s", type=float, default=1.0)
    args = parser.parse_args()

    raw = capture_serial(args.port, args.baud, args.seconds, args.startup_wait_s)
    args.raw_bin.write_bytes(raw)
    print(f"raw_bytes={len(raw)}")
    raise SystemExit(report(parse_packets(raw)))


if __name__ == "__main__":
    main()
