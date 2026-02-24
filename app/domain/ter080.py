"""Domain logic for TER080 CAE calculations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class AnnualizationResult:
    """Annualized value and metadata."""

    annual_kwh: float
    covered_days: int
    scaling_factor: float


def calculate_aetotal(efi_kwh_year: float, eff_kwh_year: float, fp: float) -> float:
    """Compute TER080 annual final energy savings.

    AETOTAL = Fp * (EFi - EFf)
    """
    return fp * (efi_kwh_year - eff_kwh_year)


def days_inclusive(start: date, end: date) -> int:
    """Return count of days including both start and end date."""
    return (end - start).days + 1


def annualize_consumption(total_kwh: float, covered_days: int) -> AnnualizationResult:
    """Scale measured kWh for partial-year coverage to annual kWh/year."""
    if covered_days <= 0:
        raise ValueError("covered_days must be > 0")
    scaling_factor = 365 / covered_days
    annual_kwh = total_kwh * scaling_factor
    return AnnualizationResult(
        annual_kwh=annual_kwh,
        covered_days=covered_days,
        scaling_factor=scaling_factor,
    )
