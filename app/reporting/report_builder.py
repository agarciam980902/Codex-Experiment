"""Report generation and exports for TER080 cases."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def build_markdown_report(case: dict[str, Any]) -> str:
    """Build a calculation report in Markdown."""
    warnings = case.get("warnings", [])
    details = case.get("details", {})

    lines = [
        f"# TER080 Calculation Report - {case['name']}",
        "",
        "## Method",
        "AETOTAL = Fp · (EFi − EFf)",
        "",
        "## Inputs",
        f"- Pathway: {case['pathway']}",
        f"- Fp: {case['fp']}",
        f"- EFi (kWh/year): {case['efi_kwh_year']:.2f}",
        f"- EFf (kWh/year): {case['eff_kwh_year']:.2f}",
        "",
        "## Results",
        f"- Δ (EFi - EFf): {case['delta_kwh_year']:.2f} kWh/year",
        f"- AETOTAL: {case['aetotal_kwh_year']:.2f} kWh/year",
        "",
        "## Assumptions and annualization",
        f"- Details: `{json.dumps(details, ensure_ascii=False)}`",
    ]
    if warnings:
        lines.extend(["", "## Warnings"]) 
        lines.extend([f"- {warning}" for warning in warnings])
    lines.extend(["", "## Validation", "- Units are kWh and kWh/year.", "- Negative values are not accepted."])
    return "\n".join(lines)


def export_json(case: dict[str, Any], output_path: str) -> Path:
    path = Path(output_path)
    path.write_text(json.dumps(case, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def export_csv(case: dict[str, Any], output_path: str) -> Path:
    path = Path(output_path)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "name",
                "pathway",
                "fp",
                "efi_kwh_year",
                "eff_kwh_year",
                "delta_kwh_year",
                "aetotal_kwh_year",
            ],
        )
        writer.writeheader()
        writer.writerow({k: case[k] for k in writer.fieldnames})
    return path
