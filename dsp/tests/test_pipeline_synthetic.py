import numpy as np

from voice_array.geometry import MicArrayGeometry
from voice_array.pipeline import run_pipeline


def _fractional_shift(signal, shift_samples):
    freqs = np.fft.rfftfreq(signal.size)
    spectrum = np.fft.rfft(signal)
    shifted = np.fft.irfft(spectrum * np.exp(-2j * np.pi * freqs * shift_samples), n=signal.size)
    return shifted


def test_pipeline_runs_on_synthetic_four_channel_audio():
    sample_rate = 16000
    geometry = MicArrayGeometry.cross(spacing_m=0.06)
    azimuth_rad = np.deg2rad(30.0)
    duration_s = 1.0
    t = np.arange(int(sample_rate * duration_s)) / sample_rate
    source = np.sin(2 * np.pi * 700 * t) + 0.25 * np.sin(2 * np.pi * 1300 * t)

    delays_samples = geometry.expected_delays(azimuth_rad) * sample_rate
    audio = np.column_stack([_fractional_shift(source, delay) for delay in delays_samples])
    audio += 0.01 * np.random.default_rng(4).normal(size=audio.shape)

    result = run_pipeline(audio, sample_rate, geometry, noise_profile_s=0.1)

    assert result.enhanced.shape[0] == audio.shape[0]
    assert np.isfinite(result.azimuth_rad)
    assert result.synchronized.shape == audio.shape

