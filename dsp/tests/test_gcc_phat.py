import numpy as np

from voice_array.gcc_phat import gcc_phat


def test_gcc_phat_estimates_integer_delay():
    sample_rate = 16000
    rng = np.random.default_rng(7)
    reference = rng.normal(0.0, 1.0, sample_rate)
    delay_samples = 12
    signal = np.concatenate([np.zeros(delay_samples), reference[:-delay_samples]])

    delay_s, confidence = gcc_phat(reference, signal, sample_rate, max_tau=0.005)

    assert abs(delay_s - (delay_samples / sample_rate)) < (1 / sample_rate)
    assert confidence > 5.0

