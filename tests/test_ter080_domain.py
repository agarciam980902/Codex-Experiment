from datetime import date

import pytest

from app.data.schemas import BillingRecord, CaseInput
from app.domain.ter080 import annualize_consumption, calculate_aetotal, days_inclusive


def test_aetotal_formula():
    assert calculate_aetotal(1000, 750, 1.2) == pytest.approx(300)


def test_annualization_logic():
    result = annualize_consumption(total_kwh=3000, covered_days=300)
    assert result.annual_kwh == pytest.approx(3650)
    assert result.scaling_factor == pytest.approx(365 / 300)


def test_days_inclusive():
    assert days_inclusive(date(2024, 1, 1), date(2024, 1, 31)) == 31


def test_validation_requires_justification_when_negative_savings():
    with pytest.raises(ValueError):
        CaseInput(name="x", pathway="certificate", fp=1.0, efi_kwh_year=100, eff_kwh_year=120)


def test_billing_record_invalid_period():
    with pytest.raises(ValueError):
        BillingRecord(carrier="gas", period_start=date(2024, 1, 10), period_end=date(2024, 1, 1), consumption_kwh=10)
