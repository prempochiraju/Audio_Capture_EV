from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
from urllib.parse import urlencode

import numpy as np

from .medical_keyterms import load_keyterms
from .serial_packets import HEADER, MAGIC_2CH


def stereo_i2s_int32_to_mono_linear16(packet: np.ndarray) -> bytes:
    samples = packet.astype(np.int64) >> 16
    mono = ((samples[:, 0] + samples[:, 1]) // 2).astype(np.int16)
    return mono.astype("<i2", copy=False).tobytes()


def pop_m2ch_packets(buffer: bytearray) -> list[np.ndarray]:
    packets: list[np.ndarray] = []
    while True:
        magic_index = buffer.find(MAGIC_2CH)
        if magic_index < 0:
            if len(buffer) > HEADER.size:
                del buffer[:-HEADER.size]
            return packets
        if magic_index > 0:
            del buffer[:magic_index]
        if len(buffer) < HEADER.size:
            return packets

        magic, _seq, frames, _reserved = HEADER.unpack_from(buffer, 0)
        if magic != MAGIC_2CH:
            del buffer[0]
            continue

        payload_bytes = frames * 2 * np.dtype("<i4").itemsize
        packet_bytes = HEADER.size + payload_bytes
        if len(buffer) < packet_bytes:
            return packets

        payload_bytes_data = bytes(buffer[HEADER.size:packet_bytes])
        payload = np.frombuffer(payload_bytes_data, dtype="<i4", count=frames * 2)
        packets.append(payload.reshape(frames, 2).copy())
        del buffer[:packet_bytes]


async def connect_deepgram(url: str, api_key: str):
    import websockets

    headers = {"Authorization": f"Token {api_key}"}
    try:
        return await websockets.connect(url, additional_headers=headers)
    except TypeError:
        return await websockets.connect(url, extra_headers=headers)


async def receive_transcripts(ws, output_text: Path | None) -> None:
    while True:
        message = await ws.recv()
        data = json.loads(message)
        if data.get("type") != "Results":
            continue
        alternatives = data.get("channel", {}).get("alternatives", [])
        if not alternatives:
            continue
        transcript = alternatives[0].get("transcript", "").strip()
        if not transcript:
            continue

        prefix = "FINAL" if data.get("is_final") else "INTERIM"
        print(f"[{prefix}] {transcript}")
        if output_text and data.get("is_final"):
            with output_text.open("a", encoding="utf-8") as handle:
                handle.write(transcript + "\n")


async def stream_serial_audio(args: argparse.Namespace) -> None:
    try:
        import serial
        from serial.tools import list_ports
    except ImportError as exc:
        raise SystemExit("Install pyserial first: python -m pip install pyserial") from exc

    api_key = os.environ.get("DEEPGRAM_API_KEY")
    if not api_key:
        raise SystemExit("Set DEEPGRAM_API_KEY first, then rerun this command.")

    params = {
        "model": args.model,
        "encoding": "linear16",
        "sample_rate": str(args.sample_rate),
        "channels": "1",
        "smart_format": "true",
        "interim_results": str(args.interim).lower(),
        "endpointing": str(args.endpointing_ms),
    }
    if args.language:
        params["language"] = args.language
    query_params: list[tuple[str, str]] = list(params.items())
    keyterms = [] if args.no_medical_keyterms else load_keyterms(args.keyterms_file)
    keyterms.extend(args.keyterm)
    for keyterm in keyterms:
        query_params.append(("keyterm", keyterm))
    url = f"wss://api.deepgram.com/v1/listen?{urlencode(query_params)}"

    ports = list(list_ports.comports())
    if ports:
        print("available_ports=" + ", ".join(f"{port.device}({port.description})" for port in ports))
    print(f"opening serial port={args.port} baud={args.baud}")

    if args.output_text and args.output_text.exists():
        args.output_text.unlink()

    async with await connect_deepgram(url, api_key) as ws:
        receiver = asyncio.create_task(receive_transcripts(ws, args.output_text))
        raw_buffer = bytearray()
        sent_packets = 0

        with serial.Serial(args.port, args.baud, timeout=0.05, dsrdtr=False, rtscts=False) as ser:
            ser.dtr = False
            ser.rts = False
            ser.reset_input_buffer()
            await asyncio.sleep(args.startup_wait_s)
            ser.reset_input_buffer()
            print("live streaming started; press Ctrl+C to stop")

            loop = asyncio.get_running_loop()
            start = loop.time()
            try:
                while args.seconds <= 0 or (loop.time() - start) < args.seconds:
                    try:
                        chunk = await asyncio.to_thread(ser.read, 8192)
                    except serial.SerialException as exc:
                        print(f"serial read stopped: {exc}")
                        break
                    if not chunk:
                        await asyncio.sleep(0)
                        continue
                    raw_buffer.extend(chunk)
                    for packet in pop_m2ch_packets(raw_buffer):
                        await ws.send(stereo_i2s_int32_to_mono_linear16(packet))
                        sent_packets += 1
            finally:
                print(f"sent_audio_packets={sent_packets}")
                await ws.send(json.dumps({"type": "CloseStream"}))
                await asyncio.sleep(1.0)
                receiver.cancel()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Live transcribe ESP32 M2CH serial audio with Deepgram.")
    parser.add_argument("--port", default="COM4")
    parser.add_argument("--baud", type=int, default=921600)
    parser.add_argument("--seconds", type=float, default=0.0, help="0 means stream until Ctrl+C")
    parser.add_argument("--sample-rate", type=int, default=16000)
    parser.add_argument("--startup-wait-s", type=float, default=2.5)
    parser.add_argument("--model", default="nova-3")
    parser.add_argument("--language", default="en-US")
    parser.add_argument("--endpointing-ms", type=int, default=300)
    parser.add_argument("--no-interim", dest="interim", action="store_false")
    parser.add_argument("--output-text", type=Path, default=Path("live_transcript.txt"))
    parser.add_argument("--no-medical-keyterms", action="store_true")
    parser.add_argument("--keyterms-file", type=Path)
    parser.add_argument("--keyterm", action="append", default=[])
    parser.set_defaults(interim=True)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    try:
        asyncio.run(stream_serial_audio(args))
    except KeyboardInterrupt:
        print("stopped")


if __name__ == "__main__":
    main()
