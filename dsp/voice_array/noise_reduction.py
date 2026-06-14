from __future__ import annotations

import numpy as np
from scipy.signal import istft, stft


def spectral_subtract(
    audio: np.ndarray,
    sample_rate: int,
    noise_profile_s: float = 0.5,
    nperseg: int = 512,
    noverlap: int = 384,
    floor: float = 0.02,
) -> np.ndarray:
    """Basic magnitude spectral subtraction using the first samples as noise."""

    audio = np.asarray(audio, dtype=np.float64)
    if audio.size == 0:
        return audio

    freqs, times, spectrum = stft(audio, fs=sample_rate, nperseg=nperseg, noverlap=noverlap)
    noise_frames = max(1, int(np.ceil(noise_profile_s / max(times[1] - times[0], 1e-9)))) if times.size > 1 else 1
    noise_mag = np.mean(np.abs(spectrum[:, :noise_frames]), axis=1, keepdims=True)

    magnitude = np.abs(spectrum)
    phase = np.exp(1j * np.angle(spectrum))
    cleaned_mag = np.maximum(magnitude - noise_mag, floor * magnitude)
    _, cleaned = istft(cleaned_mag * phase, fs=sample_rate, nperseg=nperseg, noverlap=noverlap)
    return cleaned[: audio.size]

