from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile


def load_wav_4ch(path: str | Path) -> tuple[int, np.ndarray]:
    sample_rate, audio = wavfile.read(path)
    audio = np.asarray(audio)
    if audio.ndim != 2 or audio.shape[1] != 4:
        raise ValueError(f"expected a 4-channel WAV, got shape {audio.shape}")
    return sample_rate, pcm_to_float(audio)


def write_wav_mono(path: str | Path, sample_rate: int, audio: np.ndarray) -> None:
    audio = np.asarray(audio, dtype=np.float64)
    peak = np.max(np.abs(audio)) if audio.size else 0.0
    if peak > 1.0:
        audio = audio / peak
    wavfile.write(path, sample_rate, np.int16(np.clip(audio, -1.0, 1.0) * 32767))


def pcm_to_float(audio: np.ndarray) -> np.ndarray:
    if np.issubdtype(audio.dtype, np.floating):
        return audio.astype(np.float64, copy=False)
    if audio.dtype == np.int32:
        # INMP441 24-bit samples are usually left-justified in int32 words.
        return (audio.astype(np.float64) / float(2**31)).clip(-1.0, 1.0)
    info = np.iinfo(audio.dtype)
    scale = max(abs(info.min), info.max)
    return audio.astype(np.float64) / float(scale)

