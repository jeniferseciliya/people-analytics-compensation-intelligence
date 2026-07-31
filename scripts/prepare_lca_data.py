"""Create a privacy-conscious analytical extract from the FY2025 LCA workbook."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    ROOT / "data" / "source" / f"LCA_Disclosure_Data_FY2025_Q{quarter}.xlsx"
    for quarter in range(1, 5)
]
RAW = ROOT / "data" / "raw" / "lca_analytics.csv.gz"
QUALITY = ROOT / "data" / "processed" / "source_quality_report.json"

USE_COLUMNS = [
    "CASE_NUMBER",
    "CASE_STATUS",
    "RECEIVED_DATE",
    "DECISION_DATE",
    "VISA_CLASS",
    "JOB_TITLE",
    "SOC_CODE",
    "SOC_TITLE",
    "FULL_TIME_POSITION",
    "TOTAL_WORKER_POSITIONS",
    "NEW_EMPLOYMENT",
    "CONTINUED_EMPLOYMENT",
    "CHANGE_PREVIOUS_EMPLOYMENT",
    "NEW_CONCURRENT_EMPLOYMENT",
    "CHANGE_EMPLOYER",
    "AMENDED_PETITION",
    "EMPLOYER_NAME",
    "NAICS_CODE",
    "WORKSITE_CITY",
    "WORKSITE_COUNTY",
    "WORKSITE_STATE",
    "WAGE_RATE_OF_PAY_FROM",
    "WAGE_RATE_OF_PAY_TO",
    "WAGE_UNIT_OF_PAY",
    "PREVAILING_WAGE",
    "PW_UNIT_OF_PAY",
    "PW_WAGE_LEVEL",
    "PW_OES_YEAR",
    "TOTAL_WORKSITE_LOCATIONS",
    "H_1B_DEPENDENT",
    "WILLFUL_VIOLATOR",
]

BAY_AREA_COUNTIES = {
    "ALAMEDA",
    "CONTRA COSTA",
    "MARIN",
    "NAPA",
    "SAN FRANCISCO",
    "SAN MATEO",
    "SANTA CLARA",
    "SOLANO",
    "SONOMA",
}

BAY_AREA_CITIES = {
    "BERKELEY",
    "BURLINGAME",
    "CUPERTINO",
    "DALY CITY",
    "EMERYVILLE",
    "FREMONT",
    "HAYWARD",
    "MENLO PARK",
    "MILPITAS",
    "MOUNTAIN VIEW",
    "OAKLAND",
    "PALO ALTO",
    "PLEASANTON",
    "REDWOOD CITY",
    "SAN FRANCISCO",
    "SAN JOSE",
    "SAN MATEO",
    "SAN RAMON",
    "SANTA CLARA",
    "SOUTH SAN FRANCISCO",
    "SUNNYVALE",
    "WALNUT CREEK",
}

ANNUALIZATION = {
    "YEAR": 1,
    "MONTH": 12,
    "BI-WEEKLY": 26,
    "WEEK": 52,
    "HOUR": 2080,
}


def normalize_text(series: pd.Series) -> pd.Series:
    return series.fillna("Unknown").astype(str).str.strip().replace("", "Unknown")


def annualize(value: pd.Series, unit: pd.Series) -> pd.Series:
    factors = unit.fillna("").astype(str).str.upper().map(ANNUALIZATION)
    return pd.to_numeric(value, errors="coerce") * factors


def classify_job_family(row: pd.Series) -> str:
    soc = str(row["soc_code"]).split(".")[0]
    title = f"{row['job_title']} {row['soc_title']}".upper()

    if soc in {"11-3121", "13-1071", "13-1141", "13-1151"} or any(
        term in title
        for term in ("HUMAN RESOURCES", "PEOPLE ANAL", "TALENT ACQUIS", "RECRUIT", "COMPENSATION ANAL")
    ):
        return "People & Talent"
    if soc in {"15-2031", "15-2041", "15-2051", "15-2099"} or any(
        term in title
        for term in ("DATA ANAL", "DATA SCIEN", "BUSINESS INTELLIGENCE", "BI ANALYST", "STATISTIC")
    ):
        return "Data & Analytics"
    if soc.startswith("15-"):
        return "Software & IT"
    if soc.startswith("17-"):
        return "Engineering"
    if soc.startswith("13-2") or soc in {"13-2011", "13-2051", "13-2052", "13-2053", "13-2061"}:
        return "Finance & Risk"
    if soc.startswith("13-") or soc in {"11-1021", "11-2021", "11-2022"}:
        return "Business & Operations"
    if soc.startswith(("19-", "29-")):
        return "Science & Health"
    return "Other"


def classify_action(row: pd.Series) -> str:
    checks = [
        ("new_employment", "New employment"),
        ("continued_employment", "Continued employment"),
        ("change_employer", "Change of employer"),
        ("amended_petition", "Amended petition"),
        ("change_previous_employment", "Change to prior employment"),
        ("new_concurrent_employment", "Concurrent employment"),
    ]
    for column, label in checks:
        if row[column] > 0:
            return label
    return "Other / unspecified"


def main() -> None:
    missing_sources = [str(path) for path in SOURCES if not path.exists()]
    if missing_sources:
        raise FileNotFoundError(
            "Run scripts/download_source.py first. Missing: " + ", ".join(missing_sources)
        )

    frames = []
    for path in SOURCES:
        print(f"Reading selected public-disclosure columns from {path.name}...")
        available_columns = list(pd.read_excel(path, nrows=0, engine="openpyxl").columns)
        selected_columns = [column for column in USE_COLUMNS if column in available_columns]
        if "H-1B_DEPENDENT" in available_columns:
            selected_columns.append("H-1B_DEPENDENT")
        quarter = pd.read_excel(path, usecols=selected_columns, engine="openpyxl")
        quarter = quarter.rename(columns={"H-1B_DEPENDENT": "H_1B_DEPENDENT"})
        quarter["SOURCE_FILE"] = path.name
        frames.append(quarter)
    source = pd.concat(frames, ignore_index=True)
    source.columns = source.columns.str.lower()

    date_columns = ["received_date", "decision_date"]
    for column in date_columns:
        source[column] = pd.to_datetime(source[column], errors="coerce")

    text_columns = [
        "case_status",
        "visa_class",
        "job_title",
        "soc_code",
        "soc_title",
        "full_time_position",
        "employer_name",
        "worksite_city",
        "worksite_county",
        "worksite_state",
        "wage_unit_of_pay",
        "pw_unit_of_pay",
        "pw_wage_level",
        "h_1b_dependent",
        "willful_violator",
    ]
    for column in text_columns:
        source[column] = normalize_text(source[column])

    numeric_columns = [
        "total_worker_positions",
        "new_employment",
        "continued_employment",
        "change_previous_employment",
        "new_concurrent_employment",
        "change_employer",
        "amended_petition",
        "total_worksite_locations",
    ]
    for column in numeric_columns:
        source[column] = pd.to_numeric(source[column], errors="coerce").fillna(0).clip(lower=0)

    source["employer_name"] = source["employer_name"].str.replace(r"\s+", " ", regex=True).str.upper()
    source["worksite_city"] = source["worksite_city"].str.upper()
    source["worksite_county"] = source["worksite_county"].str.upper().str.replace(" COUNTY", "", regex=False)
    source["worksite_state"] = source["worksite_state"].str.upper()

    county_match = source["worksite_county"].isin(BAY_AREA_COUNTIES)
    city_fallback = source["worksite_county"].eq("UNKNOWN") & source["worksite_city"].isin(BAY_AREA_CITIES)
    source["is_bay_area"] = source["worksite_state"].eq("CA") & (county_match | city_fallback)
    source["market_region"] = np.select(
        [source["is_bay_area"], source["worksite_state"].eq("CA")],
        ["Bay Area", "California — Other"],
        default="Outside California",
    )

    source["salary_floor_annualized"] = annualize(
        source["wage_rate_of_pay_from"], source["wage_unit_of_pay"]
    )
    source["salary_ceiling_annualized"] = annualize(
        source["wage_rate_of_pay_to"], source["wage_unit_of_pay"]
    )
    source["prevailing_wage_annualized"] = annualize(
        source["prevailing_wage"], source["pw_unit_of_pay"]
    )
    source["salary_premium_pct"] = (
        source["salary_floor_annualized"] / source["prevailing_wage_annualized"] - 1
    )
    source["processing_days"] = (source["decision_date"] - source["received_date"]).dt.days
    source["received_month"] = source["received_date"].dt.to_period("M").astype(str)
    source["is_certified"] = source["case_status"].isin(["Certified", "Certified - Withdrawn"])
    source["is_salary_valid"] = (
        source["full_time_position"].eq("Y")
        & source["salary_floor_annualized"].between(25_000, 1_000_000)
        & source["prevailing_wage_annualized"].between(25_000, 1_000_000)
    )
    source["is_below_prevailing"] = (
        source["is_salary_valid"]
        & (source["salary_floor_annualized"] + 1 < source["prevailing_wage_annualized"])
    )
    source["job_family"] = source.apply(classify_job_family, axis=1)
    source["employment_action"] = source.apply(classify_action, axis=1)

    salary_bins = [0, 75_000, 100_000, 125_000, 150_000, 200_000, np.inf]
    salary_labels = ["< $75k", "$75–100k", "$100–125k", "$125–150k", "$150–200k", "$200k+"]
    source["salary_band"] = pd.cut(
        source["salary_floor_annualized"], bins=salary_bins, labels=salary_labels, right=False
    ).astype("object").fillna("Unavailable")

    output_columns = [
        "case_number",
        "source_file",
        "case_status",
        "received_date",
        "decision_date",
        "received_month",
        "visa_class",
        "job_title",
        "soc_code",
        "soc_title",
        "job_family",
        "full_time_position",
        "total_worker_positions",
        "employment_action",
        "employer_name",
        "naics_code",
        "worksite_city",
        "worksite_county",
        "worksite_state",
        "market_region",
        "is_bay_area",
        "salary_floor_annualized",
        "salary_ceiling_annualized",
        "prevailing_wage_annualized",
        "salary_premium_pct",
        "salary_band",
        "pw_wage_level",
        "pw_oes_year",
        "processing_days",
        "is_certified",
        "is_salary_valid",
        "is_below_prevailing",
        "total_worksite_locations",
        "h_1b_dependent",
        "willful_violator",
    ]

    RAW.parent.mkdir(parents=True, exist_ok=True)
    source[output_columns].to_csv(RAW, index=False, compression="gzip")

    quality = {
        "source_rows": int(len(source)),
        "unique_cases": int(source["case_number"].nunique()),
        "duplicate_case_numbers": int(source["case_number"].duplicated().sum()),
        "certified_rows": int(source["is_certified"].sum()),
        "salary_valid_rows": int(source["is_salary_valid"].sum()),
        "bay_area_rows": int(source["is_bay_area"].sum()),
        "missing_worksite_state_rows": int(source["worksite_state"].eq("UNKNOWN").sum()),
        "unknown_wage_unit_rows": int((~source["wage_unit_of_pay"].str.upper().isin(ANNUALIZATION)).sum()),
        "below_prevailing_rows": int(source["is_below_prevailing"].sum()),
        "minimum_received_date": str(source["received_date"].min().date()),
        "maximum_received_date": str(source["received_date"].max().date()),
        "minimum_decision_date": str(source["decision_date"].min().date()),
        "maximum_decision_date": str(source["decision_date"].max().date()),
    }
    QUALITY.parent.mkdir(parents=True, exist_ok=True)
    QUALITY.write_text(json.dumps(quality, indent=2), encoding="utf-8")
    print(json.dumps(quality, indent=2))
    print(f"Wrote {RAW}")


if __name__ == "__main__":
    main()
