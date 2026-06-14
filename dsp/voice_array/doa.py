from __future__ import annotations

import numpy as np

from .geometry import MicArrayGeometry, SPEED_OF_SOUND_M_S


def estimate_doa_from_axis_delays(
    delay_x_s: float,
    delay_y_s: float,
    geometry: MicArrayGeometry,
    speed_m_s: float = SPEED_OF_SOUND_M_S,
) -> float:
    """Estimate 2D far-field azimuth from opposite-pair delays.

    `delay_x_s` is delay between x_negative and x_positive. `delay_y_s` is delay
    between y_negative and y_positive. The result is radians in `[-pi, pi]`.
    """

    sincos_x = np.clip(delay_x_s * speed_m_s / geometry.spacing_x_m, -1.0, 1.0)
    sincos_y = np.clip(delay_y_s * speed_m_s / geometry.spacing_y_m, -1.0, 1.0)
    return float(np.arctan2(sincos_y, sincos_x))


def estimate_doa_from_pairwise(
    delays: dict[tuple[int, int], tuple[float, float]],
    geometry: MicArrayGeometry,
    speed_m_s: float = SPEED_OF_SOUND_M_S,
) -> tuple[float, dict[str, float]]:
    rows = []
    values = []
    weights = []
    for (first, second), (delay_s, confidence) in delays.items():
        rows.append(geometry.positions_m[second] - geometry.positions_m[first])
        values.append(-speed_m_s * delay_s)
        weights.append(max(confidence, 1e-6))

    matrix = np.asarray(rows, dtype=np.float64)
    vector = np.asarray(values, dtype=np.float64)
    weight = np.sqrt(np.asarray(weights, dtype=np.float64))
    solution, *_ = np.linalg.lstsq(matrix * weight[:, None], vector * weight, rcond=None)
    norm = np.linalg.norm(solution)
    if norm > 1.0:
        solution = solution / norm

    azimuth = float(np.arctan2(solution[1], solution[0]))
    confidence = {
        f"{geometry.channel_names[first]}->{geometry.channel_names[second]}": pair_result[1]
        for (first, second), pair_result in delays.items()
    }
    return azimuth, confidence
