from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .geometry import MicArrayGeometry
from .io import load_wav_4ch, write_wav_mono
from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run four-channel microphone-array DSP.")
    parser.add_argument("input_wav", type=Path)
    parser.add_argument("output_wav", type=Path)
    parser.add_argument("--geometry", choices=("cross", "square"), default="cross")
    parser.add_argument("--mic-spacing-m", type=float, default=0.06)
    parser.add_argument("--noise-profile-s", type=float, default=0.5)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    sample_rate, audio = load_wav_4ch(args.input_wav)
    if args.geometry == "square":
        geometry = MicArrayGeometry.square(side_m=args.mic_spacing_m)
    else:
        geometry = MicArrayGeometry.cross(spacing_m=args.mic_spacing_m)
    result = run_pipeline(
        audio,
        sample_rate,
        geometry,
        noise_profile_s=args.noise_profile_s,
    )
    write_wav_mono(args.output_wav, sample_rate, result.enhanced)
    print(f"azimuth_deg={np.degrees(result.azimuth_rad):.1f}")
    print(f"sync_offsets_samples={result.sync_offsets_samples.tolist()}")
    print(f"doa_confidence={result.doa_confidence}")


if __name__ == "__main__":
    main()
