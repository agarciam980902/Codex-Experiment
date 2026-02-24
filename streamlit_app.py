"""Streamlit TER080 CAE Calculator MVP."""

from __future__ import annotations

import json
from datetime import date

import pandas as pd
import streamlit as st

from app.data.schemas import BillingRecord, CaseInput
from app.domain.ter080 import annualize_consumption, calculate_aetotal
from app.persistence.sqlite_store import CaseRepository
from app.reporting.report_builder import build_markdown_report, export_csv, export_json

st.set_page_config(page_title="TER080 CAE Calculator", layout="wide")

repo = CaseRepository()

if "current_case" not in st.session_state:
    st.session_state.current_case = None
if "current_report" not in st.session_state:
    st.session_state.current_report = ""

st.title("TER080 CAE Calculator (Spain CAE)")
st.caption("FICHA TER080 - Rehabilitación profunda de edificio terciario existente")


def build_case_payload(name: str, pathway: str, fp: float, efi: float, eff: float, justification: str, details: dict, warnings: list[str]) -> dict:
    case_input = CaseInput(
        name=name,
        pathway=pathway,
        fp=fp,
        efi_kwh_year=efi,
        eff_kwh_year=eff,
        justification=justification,
    )
    delta = case_input.efi_kwh_year - case_input.eff_kwh_year
    aetotal = calculate_aetotal(case_input.efi_kwh_year, case_input.eff_kwh_year, case_input.fp)
    payload = {
        "name": case_input.name,
        "pathway": case_input.pathway,
        "fp": case_input.fp,
        "efi_kwh_year": case_input.efi_kwh_year,
        "eff_kwh_year": case_input.eff_kwh_year,
        "delta_kwh_year": delta,
        "aetotal_kwh_year": aetotal,
        "warnings": warnings,
        "details": details,
    }
    return payload


tab_cert, tab_bill, tab_saved, tab_export = st.tabs([
    "Certificate input",
    "Billing input",
    "Saved cases",
    "Export/Report",
])

with tab_cert:
    st.subheader("Certificate-driven input (default)")
    with st.form("certificate_form"):
        name = st.text_input("Case name", value="Case certificate")
        col1, col2, col3 = st.columns(3)
        with col1:
            efi = st.number_input("EFi (kWh/year)", min_value=0.0, value=100000.0, step=100.0)
        with col2:
            eff = st.number_input("EFf (kWh/year)", min_value=0.0, value=80000.0, step=100.0)
        with col3:
            fp = st.number_input("Fp", min_value=0.0001, value=1.0, step=0.1, format="%.4f")

        justification = st.text_area("Justification (required if EFf > EFi)", value="")
        submit_cert = st.form_submit_button("Calculate from certificate")

    if submit_cert:
        warnings: list[str] = []
        if eff > efi:
            warnings.append("EFf is greater than EFi; negative savings. Justification required.")
            st.warning(warnings[-1])
        try:
            payload = build_case_payload(name, "certificate", fp, efi, eff, justification, {"source": "certificate direct values"}, warnings)
            st.session_state.current_case = payload
            st.session_state.current_report = build_markdown_report(payload)
            st.success("Calculation done. Check Export/Report tab.")
            st.json(payload)
        except Exception as exc:
            st.error(str(exc))

with tab_bill:
    st.subheader("Billing-driven input")
    st.write("Provide records for before and after intervention. Values must be in kWh.")

    default_df = pd.DataFrame(
        [
            {"carrier": "electricity", "period_start": date(2023, 1, 1), "period_end": date(2023, 1, 31), "consumption_kwh": 1000.0},
        ]
    )

    fp_bill = st.number_input("Fp (billing)", min_value=0.0001, value=1.0, step=0.1, format="%.4f", key="fp_bill")
    case_name_bill = st.text_input("Case name", value="Case billing", key="case_name_bill")

    st.markdown("**Before intervention (EFi source)**")
    before_df = st.data_editor(default_df, num_rows="dynamic", key="before_df")

    st.markdown("**After intervention (EFf source)**")
    after_df = st.data_editor(default_df, num_rows="dynamic", key="after_df")

    justification_bill = st.text_area("Justification (required if EFf > EFi)", key="justification_bill")

    if st.button("Calculate from billing"):
        warnings: list[str] = []
        try:
            before_records = [BillingRecord(**row) for row in before_df.to_dict(orient="records")]
            after_records = [BillingRecord(**row) for row in after_df.to_dict(orient="records")]

            total_before = sum(r.consumption_kwh for r in before_records)
            total_after = sum(r.consumption_kwh for r in after_records)
            days_before = sum(r.days_covered for r in before_records)
            days_after = sum(r.days_covered for r in after_records)

            annual_before = annualize_consumption(total_before, days_before)
            annual_after = annualize_consumption(total_after, days_after)

            if days_before < 300:
                warnings.append(f"Before period coverage is {days_before} days (<300); annualization uncertainty is high.")
            if days_after < 300:
                warnings.append(f"After period coverage is {days_after} days (<300); annualization uncertainty is high.")

            payload = build_case_payload(
                case_name_bill,
                "billing",
                fp_bill,
                annual_before.annual_kwh,
                annual_after.annual_kwh,
                justification_bill,
                {
                    "before": {
                        "total_kwh": total_before,
                        "covered_days": days_before,
                        "scaling_factor": annual_before.scaling_factor,
                    },
                    "after": {
                        "total_kwh": total_after,
                        "covered_days": days_after,
                        "scaling_factor": annual_after.scaling_factor,
                    },
                    "assumption": "Annualization by linear scaling with days covered",
                },
                warnings,
            )
            st.session_state.current_case = payload
            st.session_state.current_report = build_markdown_report(payload)
            if warnings:
                for warning in warnings:
                    st.warning(warning)
            st.success("Calculation done. Check Export/Report tab.")
            st.json(payload)
        except Exception as exc:
            st.error(str(exc))

with tab_saved:
    st.subheader("Saved cases")
    cases = repo.list_cases()
    if not cases:
        st.info("No saved cases yet.")
    else:
        table_data = [
            {
                "id": c.id,
                "name": c.name,
                "pathway": c.pathway,
                "fp": c.fp,
                "EFi": c.efi_kwh_year,
                "EFf": c.eff_kwh_year,
                "Δ": c.delta_kwh_year,
                "AETOTAL": c.aetotal_kwh_year,
                "created_at": c.created_at,
            }
            for c in cases
        ]
        st.dataframe(pd.DataFrame(table_data), use_container_width=True)

with tab_export:
    st.subheader("Export / Report")
    if st.session_state.current_case is None:
        st.info("Run a calculation first from Certificate or Billing tabs.")
    else:
        case = st.session_state.current_case
        st.markdown("### Current results")
        st.write(f"EFi: **{case['efi_kwh_year']:.2f} kWh/year**")
        st.write(f"EFf: **{case['eff_kwh_year']:.2f} kWh/year**")
        st.write(f"Δ: **{case['delta_kwh_year']:.2f} kWh/year**")
        st.write(f"Fp: **{case['fp']:.4f}**")
        st.write(f"AETOTAL: **{case['aetotal_kwh_year']:.2f} kWh/year**")

        if case["warnings"]:
            st.error("Warnings present:")
            for warning in case["warnings"]:
                st.write(f"- {warning}")

        st.markdown("### Calculation Report (Markdown)")
        st.code(st.session_state.current_report, language="markdown")

        col_save, col_json, col_csv = st.columns(3)
        with col_save:
            if st.button("Save case to SQLite"):
                case_id = repo.save_case(case)
                st.success(f"Saved case #{case_id}")
        with col_json:
            if st.button("Export JSON"):
                path = export_json(case, f"export_case_{case['name'].replace(' ', '_')}.json")
                st.success(f"Exported {path}")
                st.download_button("Download JSON", data=json.dumps(case, indent=2, ensure_ascii=False), file_name=path.name)
        with col_csv:
            if st.button("Export CSV"):
                path = export_csv(case, f"export_case_{case['name'].replace(' ', '_')}.csv")
                st.success(f"Exported {path}")
                st.download_button("Download CSV", data=path.read_text(encoding='utf-8'), file_name=path.name)
