from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import requests

from .medical_keyterms import dedupe_keyterms, load_keyterms


DEEPGRAM_LISTEN_URL = "https://api.deepgram.com/v1/listen"


def extract_transcript(response_json: dict[str, Any]) -> str:
    channels = response_json.get("results", {}).get("channels", [])
    transcripts: list[str] = []
    for channel in channels:
        alternatives = channel.get("alternatives", [])
        if alternatives:
            transcript = alternatives[0].get("transcript", "")
            if transcript:
                transcripts.append(transcript)
    return "\n".join(transcripts)


def transcribe_file(
    audio_path: Path,
    api_key: str,
    model: str = "nova-3",
    smart_format: bool = True,
    language: str | None = None,
    keyterms: list[str] | None = None,
) -> dict[str, Any]:
    params: list[tuple[str, str]] = [
        ("model", model),
        ("smart_format", str(smart_format).lower()),
    ]
    if language:
        params.append(("language", language))
    for keyterm in dedupe_keyterms(keyterms or []):
        params.append(("keyterm", keyterm))

    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": "audio/wav",
    }
    with audio_path.open("rb") as audio_file:
        response = requests.post(
            DEEPGRAM_LISTEN_URL,
            params=params,
            headers=headers,
            data=audio_file,
            timeout=120,
        )
    if response.status_code >= 400:
        raise RuntimeError(f"Deepgram error {response.status_code}: {response.text}")
    return response.json()


def main() -> None:
    parser = argparse.ArgumentParser(description="Transcribe a WAV file with Deepgram.")
    parser.add_argument("input_wav", type=Path)
    parser.add_argument("--output-json", type=Path)
    parser.add_argument("--output-text", type=Path)
    parser.add_argument("--model", default="nova-3")
    parser.add_argument("--language")
    parser.add_argument("--no-smart-format", action="store_true")
    parser.add_argument("--no-medical-keyterms", action="store_true")
    parser.add_argument("--keyterms-file", type=Path)
    parser.add_argument("--keyterm", action="append", default=[])
    args = parser.parse_args()

    api_key = os.environ.get("DEEPGRAM_API_KEY")
    if not api_key:
        raise SystemExit("Set DEEPGRAM_API_KEY first, then rerun this command.")

    keyterms = [] if args.no_medical_keyterms else load_keyterms(args.keyterms_file)
    keyterms.extend(args.keyterm)

    result = transcribe_file(
        args.input_wav,
        api_key=api_key,
        model=args.model,
        smart_format=not args.no_smart_format,
        language=args.language,
        keyterms=keyterms,
    )
    transcript = extract_transcript(result)

    print(transcript if transcript else "(no transcript returned)")

    if args.output_json:
        args.output_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
    if args.output_text:
        args.output_text.write_text(transcript + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
