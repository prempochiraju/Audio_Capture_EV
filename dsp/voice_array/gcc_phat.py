from __future__ import annotations

import numpy as np


def gcc_phat(
    reference: np.ndarray,
    signal: np.ndarray,
    sample_rate: int,
    max_tau: float | None = None,
    interp: int = 8,
) -> tuple[float, float]:
    """Estimate delay between reference and signal with GCC-PHAT.

    Returns `(delay_seconds, confidence)`. A positive delay means `signal`
    lags `reference`.
    """

    reference = np.asarray(reference, dtype=np.float64)
    signal = np.asarray(signal, dtype=np.float64)
    n = reference.size + signal.size
    nfft = 1 << (n - 1).bit_length()

    reference_fft = np.fft.rfft(reference, n=nfft)
    signal_fft = np.fft.rfft(signal, n=nfft)
    cross_power = reference_fft * np.conj(signal_fft)
    denom = np.abs(cross_power)
    cross_power = cross_power / np.maximum(denom, 1e-12)

    cc = np.fft.irfft(cross_power, n=interp * nfft)
    max_shift = int(interp * nfft / 2)
    if max_tau is not None:
        max_shift = min(max_shift, int(interp * sample_rate * max_tau))

    cc = np.concatenate((cc[-max_shift:], cc[: max_shift + 1]))
    peak_index = int(np.argmax(np.abs(cc)))
    shift = peak_index - max_shift
    delay_s = -shift / float(interp * sample_rate)
    confidence = float(np.abs(cc[peak_index]) / (np.mean(np.abs(cc)) + 1e-12))
    return delay_s, confidence


def pairwise_gcc_phat(
    audio: np.ndarray,
    sample_rate: int,
    pairs: tuple[tuple[int, int], ...] = ((0, 1), (2, 3), (0, 2), (0, 3), (1, 2), (1, 3)),
    max_tau: float | None = None,
) -> dict[tuple[int, int], tuple[float, float]]:
    return {
        pair: gcc_phat(audio[:, pair[0]], audio[:, pair[1]], sample_rate, max_tau=max_tau)
        for pair in pairs
    }

