from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .beamforming import delay_and_sum
from .doa import estimate_doa_from_pairwise
from .gcc_phat import pairwise_gcc_phat
from .geometry import MicArrayGeometry, SPEED_OF_SOUND_M_S
from .noise_reduction import spectral_subtract
from .sync import synchronize_channels


@dataclass(frozen=True)
class PipelineResult:
    enhanced: np.ndarray
    synchronized: np.ndarray
    sync_offsets_samples: np.ndarray
    pair_delays: dict[tuple[int, int], tuple[float, float]]
    azimuth_rad: float
    doa_confidence: dict[str, float]


def run_pipeline(
    audio: np.ndarray,
    sample_rate: int,
    geometry: MicArrayGeometry,
    speed_m_s: float = SPEED_OF_SOUND_M_S,
    sync_max_offset_s: float = 0.01,
    noise_profile_s: float = 0.5,
) -> PipelineResult:
    max_tau = geometry.max_baseline_m / speed_m_s
    synchronized, offsets = synchronize_channels(
        audio,
        sample_rate,
        reference_channel=0,
        max_offset_s=sync_max_offset_s,
    )
    pair_delays = pairwise_gcc_phat(synchronized, sample_rate, max_tau=max_tau)
    azimuth, doa_confidence = estimate_doa_from_pairwise(pair_delays, geometry, speed_m_s=speed_m_s)
    beamformed = delay_and_sum(synchronized, sample_rate, geometry, azimuth, speed_m_s=speed_m_s)
    enhanced = spectral_subtract(beamformed, sample_rate, noise_profile_s=noise_profile_s)
    return PipelineResult(
        enhanced=enhanced,
        synchronized=synchronized,
        sync_offsets_samples=offsets,
        pair_delays=pair_delays,
        azimuth_rad=azimuth,
        doa_confidence=doa_confidence,
    )
