"""Engine formulas as plain Python functions. No AI here: same inputs, same answer, every time.

Units are part of the names (bore_mm, displacement_cc) because mixing up mm and cm is the easiest mistake to make."""

import math


def _check_positive(**values: float) -> None:
    for name, value in values.items():
        if not 0 < value < math.inf:
            raise ValueError(f"{name} must be a positive number, got {value}")


def _check_ratio(compression_ratio: float) -> None:
    if not 1 < compression_ratio < math.inf:
        raise ValueError(f"compression_ratio must be greater than 1, got {compression_ratio}")


def displacement(bore_mm: float, stroke_mm: float, cylinders: int) -> dict:
    """Volume swept by the pistons: circle area x stroke x number of cylinders."""
    _check_positive(bore_mm=bore_mm, stroke_mm=stroke_mm, cylinders=cylinders)
    per_cylinder_cc = math.pi / 4 * bore_mm**2 * stroke_mm / 1000  # 1 cc = 1000 mm^3
    return {"per_cylinder_cc": per_cylinder_cc, "total_cc": per_cylinder_cc * cylinders}


def clearance_volume(bore_mm: float, stroke_mm: float, compression_ratio: float) -> dict:
    """Volume left above the piston at top dead center, worked backwards from a known compression ratio."""
    _check_ratio(compression_ratio)
    swept_cc = displacement(bore_mm, stroke_mm, 1)["per_cylinder_cc"]
    return {"clearance_volume_cc": swept_cc / (compression_ratio - 1)}


def compression_ratio(bore_mm: float, stroke_mm: float, clearance_volume_cc: float) -> dict:
    """(swept + clearance) / clearance: how much the mixture is squeezed."""
    _check_positive(clearance_volume_cc=clearance_volume_cc)
    swept_cc = displacement(bore_mm, stroke_mm, 1)["per_cylinder_cc"]
    return {"compression_ratio": (swept_cc + clearance_volume_cc) / clearance_volume_cc}


def otto_efficiency(compression_ratio: float, gamma: float = 1.4) -> dict:
    """Ideal air-standard Otto cycle: 1 - r^(1 - gamma). A real engine gets roughly half of this."""
    _check_ratio(compression_ratio)
    if not 1 < gamma < 2:
        raise ValueError(f"gamma must be between 1 and 2 (air is 1.4), got {gamma}")
    return {"efficiency_percent": 100 * (1 - compression_ratio ** (1 - gamma))}


def mean_piston_speed(stroke_mm: float, rpm: float) -> dict:
    """The piston covers the stroke twice (down and up) in every revolution."""
    _check_positive(stroke_mm=stroke_mm, rpm=rpm)
    return {"mean_piston_speed_m_per_s": 2 * (stroke_mm / 1000) * (rpm / 60)}


def percent_change(old: float, new: float) -> dict:
    """How far a value moved, in its own units and in percent."""
    if old == 0:
        raise ValueError("percent change from 0 is undefined")
    return {"difference": new - old, "percent": 100 * (new - old) / abs(old)}
