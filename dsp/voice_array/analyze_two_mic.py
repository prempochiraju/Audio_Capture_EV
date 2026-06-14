from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from .gcc_phat import gcc_phat
from .io import pcm_to_float


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a two-mic stereo WAV delay.")
    parser.add_argument("input_wav", type=Path)
    parser.add_argument("--mic-spacing-m", type=float, default=0.06)
    parser.add_argument("--speed-m-s", type=float, default=343.0)
    args = parser.parse_args()

    sample_rate, audio = wavfile.read(args.input_wav)
    audio = pcm_to_float(np.asarray(audio))
    if audio.ndim != 2 or audio.shape[1] != 2:
        raise SystemExit(f"expected stereo WAV, got shape {audio.shape}")

    max_tau = args.mic_spacing_m / args.speed_m_s
    delay_s, confidence = gcc_phat(audio[:, 0], audio[:, 1], sample_rate, max_tau=max_tau)
    delay_us = delay_s * 1_000_000.0
    delay_samples = delay_s * sample_rate

    if abs(delay_s) < 0.5 / sample_rate:
        side = "center/unclear"
    elif delay_s > 0:
        side = "closer to left mic"
    else:
        side = "closer to right mic"

    print(f"sample_rate={sample_rate}")
    print(f"delay_samples={delay_samples:.2f}")
    print(f"delay_us={delay_us:.1f}")
    print(f"confidence={confidence:.2f}")
    print(f"result={side}")


if __name__ == "__main__":
    main()

