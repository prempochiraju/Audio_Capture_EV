from __future__ import annotations

import numpy as np

from .geometry import MicArrayGeometry, SPEED_OF_SOUND_M_S
from .sync import shift_signal


def delay_and_sum(
    audio: np.ndarray,
    sample_rate: int,
    geometry: MicArrayGeometry,
    azimuth_rad: float,
    speed_m_s: float = SPEED_OF_SOUND_M_S,
) -> np.ndarray:
    """Far-field integer-delay delay-and-sum beamforming."""

    delays_s = geometry.expected_delays(azimuth_rad, speed_m_s=speed_m_s)
    delays_samples = np.rint(delays_s * sample_rate).astype(int)
    target = int(np.min(delays_samples))
    aligned = []
    for channel in range(audio.shape[1]):
        aligned.append(shift_signal(audio[:, channel], int(delays_samples[channel] - target)))
    return np.mean(np.column_stack(aligned), axis=1)

