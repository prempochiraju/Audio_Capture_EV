from __future__ import annotations

from dataclasses import dataclass

import numpy as np


SPEED_OF_SOUND_M_S = 343.0


@dataclass(frozen=True)
class MicArrayGeometry:
    """2D microphone geometry."""

    positions_m: np.ndarray
    channel_names: tuple[str, str, str, str] = (
        "x_negative",
        "x_positive",
        "y_negative",
        "y_positive",
    )

    @classmethod
    def cross(cls, spacing_m: float = 0.06) -> "MicArrayGeometry":
        half = spacing_m / 2.0
        return cls(
            positions_m=np.array(
                [
                    [-half, 0.0],
                    [half, 0.0],
                    [0.0, -half],
                    [0.0, half],
                ],
                dtype=np.float64,
            )
        )

    @classmethod
    def square(cls, side_m: float = 0.06) -> "MicArrayGeometry":
        half = side_m / 2.0
        return cls(
            positions_m=np.array(
                [
                    [-half, half],
                    [half, half],
                    [-half, -half],
                    [half, -half],
                ],
                dtype=np.float64,
            ),
            channel_names=(
                "front_left",
                "front_right",
                "rear_left",
                "rear_right",
            ),
        )

    @property
    def spacing_x_m(self) -> float:
        return float(self.positions_m[1, 0] - self.positions_m[0, 0])

    @property
    def spacing_y_m(self) -> float:
        return float(self.positions_m[3, 1] - self.positions_m[2, 1])

    @property
    def max_baseline_m(self) -> float:
        diffs = self.positions_m[:, None, :] - self.positions_m[None, :, :]
        return float(np.max(np.linalg.norm(diffs, axis=2)))

    def expected_delays(self, azimuth_rad: float, speed_m_s: float = SPEED_OF_SOUND_M_S) -> np.ndarray:
        """Return per-channel far-field delays relative to the array origin."""

        direction = np.array([np.cos(azimuth_rad), np.sin(azimuth_rad)], dtype=np.float64)
        return -self.positions_m @ direction / speed_m_s
