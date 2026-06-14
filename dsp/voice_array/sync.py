from __future__ import annotations

import numpy as np

from .gcc_phat import gcc_phat


def shift_signal(signal: np.ndarray, shift_samples: int) -> np.ndarray:
    """Shift signal left for positive values and right for negative values."""

    output = np.zeros_like(signal)
    if shift_samples > 0:
        output[:-shift_samples] = signal[shift_samples:]
    elif shift_samples < 0:
        output[-shift_samples:] = signal[:shift_samples]
    else:
        output[:] = signal
    return output


def synchronize_channels(
    audio: np.ndarray,
    sample_rate: int,
    reference_channel: int = 0,
    max_offset_s: float = 0.01,
) -> tuple[np.ndarray, np.ndarray]:
    """Align channels to a reference using GCC-PHAT delay estimates."""

    audio = np.asarray(audio, dtype=np.float64)
    aligned = np.zeros_like(audio)
    aligned[:, reference_channel] = audio[:, reference_channel]
    offsets = np.zeros(audio.shape[1], dtype=np.int64)

    reference = audio[:, reference_channel]
    for channel in range(audio.shape[1]):
        if channel == reference_channel:
            continue
        delay_s, _ = gcc_phat(reference, audio[:, channel], sample_rate, max_tau=max_offset_s)
        shift = int(round(delay_s * sample_rate))
        offsets[channel] = shift
        aligned[:, channel] = shift_signal(audio[:, channel], shift)

    return aligned, offsets

