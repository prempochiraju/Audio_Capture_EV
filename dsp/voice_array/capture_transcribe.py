from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

from .medical_keyterms import load_keyterms
from .record_serial import record_to_wav
from .transcribe_deepgram import extract_transcript, transcribe_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Record ESP32 audio and transcribe it with Deepgram.")
    parser.add_argument("--port", default="COM4")
    parser.add_argument("--baud", type=int, default=921600)
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--sample-rate", type=int, default=16000)
    parser.add_argument("--channels", type=int, choices=(2, 4), default=2)
    parser.add_argument("--startup-wait-s", type=float, default=2.5)
    parser.add_argument("--wav", type=Path, default=Path("capture.wav"))
    parser.add_argument("--output-json", type=Path)
    parser.add_argument("--output-text", type=Path, default=Path("transcript.txt"))
    parser.add_argument("--model", default="nova-3")
    parser.add_argument("--language")
    parser.add_argument("--no-medical-keyterms", action="store_true")
    parser.add_argument("--keyterms-file", type=Path)
    parser.add_argument("--keyterm", action="append", default=[])
    args = parser.parse_args()

    api_key = os.environ.get("DEEPGRAM_API_KEY")
    if not api_key:
        raise SystemExit("Set DEEPGRAM_API_KEY first, then rerun this command.")

    raw_path = Path(tempfile.gettempdir()) / "esp32_capture.raw.bin"
    print(f"recording {args.seconds:g}s from {args.port}...")
    audio, sequences, raw_bytes, statuses = record_to_wav(
        output_wav=args.wav,
        port=args.port,
        baud=args.baud,
        seconds=args.seconds,
        sample_rate=args.sample_rate,
        channels=args.channels,
        startup_wait_s=args.startup_wait_s,
        raw_bin=raw_path,
    )
    missing = sum(
        1
        for previous, current in zip(sequences, sequences[1:])
        if ((previous + 1) & 0xFFFFFFFF) != current
    )
    print(f"raw_bytes={raw_bytes} decoded_packets={len(sequences)} missing_sequence_jumps={missing}")
    print(f"packet_status_counts={statuses}")
    print(f"wrote {args.wav} samples={audio.shape[0]} channels={audio.shape[1]}")
    if audio.shape[0] == 0:
        raise SystemExit("No serial audio packets decoded; check COM port, firmware mode, and serial monitor.")

    print(f"transcribing {args.wav} with Deepgram...")
    keyterms = [] if args.no_medical_keyterms else load_keyterms(args.keyterms_file)
    keyterms.extend(args.keyterm)
    result = transcribe_file(
        args.wav,
        api_key=api_key,
        model=args.model,
        smart_format=True,
        language=args.language,
        keyterms=keyterms,
    )
    transcript = extract_transcript(result)
    print(transcript if transcript else "(no transcript returned)")

    if args.output_json:
        import json

        args.output_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
    if args.output_text:
        args.output_text.write_text(transcript + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
