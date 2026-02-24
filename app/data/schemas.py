"""Data schemas and validation rules for TER080."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

from app.domain.ter080 import days_inclusive


@dataclass
class BillingRecord:
    """One consumption record from utility billing."""

    carrier: str
    period_start: date
    period_end: date
    consumption_kwh: float

    def __post_init__(self) -> None:
        if not self.carrier.strip():
            raise ValueError("carrier cannot be empty")
        if self.period_end < self.period_start:
            raise ValueError("period_end must be on/after period_start")
        if self.consumption_kwh < 0:
            raise ValueError("consumption_kwh cannot be negative")

    @property
    def days_covered(self) -> int:
        return days_inclusive(self.period_start, self.period_end)


@dataclass
class CaseInput:
    """Case input payload for storage and reporting."""

    name: str
    pathway: Literal["certificate", "billing"]
    fp: float
    efi_kwh_year: float
    eff_kwh_year: float
    justification: str | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("name cannot be empty")
        if self.pathway not in ("certificate", "billing"):
            raise ValueError("pathway must be 'certificate' or 'billing'")
        if self.fp <= 0:
            raise ValueError("fp must be > 0")
        if self.efi_kwh_year < 0 or self.eff_kwh_year < 0:
            raise ValueError("energy values cannot be negative")
        if self.eff_kwh_year > self.efi_kwh_year and not (self.justification or "").strip():
            raise ValueError("Justification is required when EFf > EFi")
