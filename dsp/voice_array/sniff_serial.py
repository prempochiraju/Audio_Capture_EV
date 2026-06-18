from __future__ import annotations

import argparse
import time


def main() -> None:
    parser = argparse.ArgumentParser(description="Print raw serial byte count and preview.")
    parser.add_argument("--port", default="COM5")
    parser.add_argument("--baud", type=int, default=921600)
    parser.add_argument("--seconds", type=float, default=5.0)
    args = parser.parse_args()

    try:
        import serial
        from serial.tools import list_ports
    except ImportError as exc:
        raise SystemExit("Install pyserial first: python -m pip install pyserial") from exc

    ports = list(list_ports.comports())
    print("available_ports=" + ", ".join(f"{port.device}({port.description})" for port in ports))

    raw = bytearray()
    with serial.Serial(args.port, args.baud, timeout=0.2, dsrdtr=False, rtscts=False) as ser:
        ser.dtr = False
        ser.rts = False
        ser.reset_input_buffer()
        end = time.monotonic() + args.seconds
        while time.monotonic() < end:
            raw.extend(ser.read(8192))

    preview = bytes(raw[:128])
    print(f"raw_bytes={len(raw)}")
    print(f"preview_hex={preview.hex(' ')}")
    print(f"preview_text={preview!r}")


if __name__ == "__main__":
    main()

