"""Build people-analytics marts and dashboard payload from the LCA extract."""

from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "lca_analytics.csv.gz"
PROCESSED = ROOT / "data" / "processed"
DASHBOARD_DATA = ROOT / "dashboard" / "data" / "dashboard.json"
DATABASE = PROCESSED / "talent_scope.duckdb"

FAMILY_ORDER = [
    "All roles",
    "People & Talent",
    "Data & Analytics",
    "Software & IT",
    "Business & Operations",
    "Finance & Risk",
    "Engineering",
    "Science & Health",
    "Other",
]

MARKET_ORDER = [
    "United States",
    "Bay Area",
    "California — Other",
    "Outside California",
]

SALARY_ORDER = ["< $75k", "$75–100k", "$100–125k", "$125–150k", "$150–200k", "$200k+"]


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def safe_number(value: float | int | np.number | None, digits: int = 1):
    if value is None or pd.isna(value) or np.isinf(value):
        return None
    rounded = round(float(value), digits)
    return int(rounded) if digits == 0 else rounded


def records(frame: pd.DataFrame) -> list[dict]:
    clean = frame.replace({np.nan: None, np.inf: None, -np.inf: None})
    return clean.to_dict(orient="records")


def filter_segment(data: pd.DataFrame, family: str, market: str) -> pd.DataFrame:
    segment = data
    if family != "All roles":
        segment = segment[segment["job_family"].eq(family)]
    if market != "United States":
        segment = segment[segment["market_region"].eq(market)]
    return segment


def top_groups(
    data: pd.DataFrame,
    group_columns: list[str],
    label_column: str,
    limit: int = 10,
) -> pd.DataFrame:
    certified = data[data["is_certified"]].copy()
    if certified.empty:
        return pd.DataFrame(columns=[label_column, "filings", "positions", "median_salary_floor"])
    grouped = (
        certified.groupby(group_columns, dropna=False)
        .agg(
            filings=("case_number", "size"),
            positions=("total_worker_positions", "sum"),
            median_salary_floor=("salary_floor_annualized", "median"),
        )
        .reset_index()
        .sort_values(["positions", "filings"], ascending=False)
        .head(limit)
    )
    return grouped.rename(columns={group_columns[0]: label_column})


def main() -> None:
    if not RAW.exists():
        raise FileNotFoundError(f"Run scripts/prepare_lca_data.py first: {RAW}")

    print("Loading analytical extract...")
    data = pd.read_csv(RAW, low_memory=False, parse_dates=["received_date", "decision_date"])
    bool_columns = ["is_bay_area", "is_certified", "is_salary_valid", "is_below_prevailing"]
    for column in bool_columns:
        if data[column].dtype != bool:
            data[column] = data[column].astype(str).str.lower().eq("true")

    source_rows = len(data)
    duplicate_rows = int(data["case_number"].duplicated(keep=False).sum())
    status_priority = {
        "Certified": 1,
        "Denied": 2,
        "Withdrawn": 3,
        "Certified - Withdrawn": 4,
    }
    data["status_priority"] = data["case_status"].map(status_priority).fillna(0)
    data = (
        data.sort_values(["case_number", "decision_date", "status_priority", "source_file"])
        .drop_duplicates("case_number", keep="last")
        .drop(columns="status_priority")
        .reset_index(drop=True)
    )
    data["decision_month"] = data["decision_date"].dt.to_period("M").astype(str)

    national_medians: dict[str, float] = {}
    for family in FAMILY_ORDER:
        family_data = filter_segment(data, family, "United States")
        valid = family_data[family_data["is_certified"] & family_data["is_salary_valid"]]
        national_medians[family] = valid["salary_floor_annualized"].median()

    summary_rows: list[dict] = []
    monthly_rows: list[dict] = []
    employer_rows: list[dict] = []
    occupation_rows: list[dict] = []
    salary_rows: list[dict] = []
    pipeline_rows: list[dict] = []
    wage_level_rows: list[dict] = []
    action_rows: list[dict] = []
    geography_rows: list[dict] = []
    segments: dict[str, dict] = {}

    for family in FAMILY_ORDER:
        for market in MARKET_ORDER:
            segment = filter_segment(data, family, market).copy()
            if segment.empty:
                continue
            key = f"{slug(family)}__{slug(market)}"
            certified = segment[segment["is_certified"]].copy()
            valid = certified[certified["is_salary_valid"]].copy()
            total_positions = certified["total_worker_positions"].sum()

            employer_market = top_groups(certified, ["employer_name"], "employer", 12)
            occupation_market = top_groups(certified, ["soc_title"], "occupation", 12)
            top_ten_positions = employer_market.head(10)["positions"].sum()
            concentration = top_ten_positions / total_positions if total_positions else np.nan
            national_median = national_medians[family]
            segment_median = valid["salary_floor_annualized"].median()
            market_delta = segment_median / national_median - 1 if national_median else np.nan

            summary = {
                "segment_key": key,
                "job_family": family,
                "market": market,
                "cases": len(segment),
                "certified_filings": len(certified),
                "certified_positions": safe_number(total_positions, 0),
                "new_employment_positions": safe_number(
                    certified.loc[
                        certified["employment_action"].eq("New employment"), "total_worker_positions"
                    ].sum(),
                    0,
                ),
                "certification_rate_pct": safe_number(len(certified) / len(segment) * 100),
                "median_salary_floor": safe_number(segment_median, 0),
                "salary_floor_p25": safe_number(valid["salary_floor_annualized"].quantile(0.25), 0),
                "salary_floor_p75": safe_number(valid["salary_floor_annualized"].quantile(0.75), 0),
                "median_premium_pct": safe_number(valid["salary_premium_pct"].median() * 100),
                "market_salary_delta_pct": safe_number(market_delta * 100),
                "median_processing_days": safe_number(segment["processing_days"].median(), 0),
                "p90_processing_days": safe_number(segment["processing_days"].quantile(0.9), 0),
                "top_10_employer_share_pct": safe_number(concentration * 100),
                "low_premium_share_pct": safe_number(
                    valid["salary_premium_pct"].le(0.02).mean() * 100 if len(valid) else np.nan
                ),
                "below_prevailing_cases": int(valid["is_below_prevailing"].sum()),
            }
            summary_rows.append(summary)

            monthly = (
                segment.groupby("decision_month")
                .agg(
                    cases=("case_number", "size"),
                    certified_filings=("is_certified", "sum"),
                    positions=("total_worker_positions", lambda s: s[segment.loc[s.index, "is_certified"]].sum()),
                )
                .reset_index()
                .sort_values("decision_month")
            )
            monthly["segment_key"] = key
            monthly_rows.extend(records(monthly))

            employer_market["segment_key"] = key
            employer_rows.extend(records(employer_market))
            occupation_market["segment_key"] = key
            occupation_rows.extend(records(occupation_market))

            salary = (
                valid.groupby("salary_band", observed=True)
                .size()
                .reindex(SALARY_ORDER, fill_value=0)
                .rename("filings")
                .reset_index()
            )
            salary["segment_key"] = key
            salary_rows.extend(records(salary))

            pipeline = segment.groupby("case_status").size().rename("cases").reset_index()
            pipeline["segment_key"] = key
            pipeline_rows.extend(records(pipeline))

            wage_levels = (
                valid.assign(
                    pw_wage_level=valid["pw_wage_level"].replace(
                        {"I": "Level I", "II": "Level II", "III": "Level III", "IV": "Level IV"}
                    )
                )
                .groupby("pw_wage_level")
                .size()
                .rename("filings")
                .reset_index()
                .sort_values("filings", ascending=False)
                .head(8)
            )
            wage_levels["segment_key"] = key
            wage_level_rows.extend(records(wage_levels))

            actions = (
                certified.groupby("employment_action")
                .agg(filings=("case_number", "size"), positions=("total_worker_positions", "sum"))
                .reset_index()
                .sort_values("positions", ascending=False)
            )
            actions["segment_key"] = key
            action_rows.extend(records(actions))

            geo_column = "worksite_city" if market == "Bay Area" else "worksite_state"
            geo_label = "city" if market == "Bay Area" else "state"
            geography = top_groups(certified, [geo_column], geo_label, 12)
            geography["segment_key"] = key
            geography_rows.extend(records(geography))

            insight_parts = []
            if market != "United States" and summary["market_salary_delta_pct"] is not None:
                direction = "above" if summary["market_salary_delta_pct"] >= 0 else "below"
                insight_parts.append(
                    f"The median annualized salary floor is {abs(summary['market_salary_delta_pct']):.1f}% "
                    f"{direction} the national median for this role family."
                )
            else:
                insight_parts.append(
                    f"The median annualized salary floor is ${summary['median_salary_floor']:,.0f}; "
                    f"the middle 50% runs from ${summary['salary_floor_p25']:,.0f} to "
                    f"${summary['salary_floor_p75']:,.0f}."
                )
            insight_parts.append(
                f"The ten largest employers account for {summary['top_10_employer_share_pct']:.1f}% "
                "of certified worker positions in this view."
            )
            insight_parts.append(
                f"{summary['low_premium_share_pct']:.1f}% of valid certified filings set the salary floor "
                "within 2% of the prevailing-wage benchmark."
            )

            segments[key] = {
                "summary": summary,
                "monthly": records(monthly),
                "employers": records(employer_market),
                "occupations": records(occupation_market),
                "salary_bands": records(salary),
                "pipeline": records(pipeline),
                "wage_levels": records(wage_levels),
                "actions": records(actions),
                "geography": records(geography),
                "insights": insight_parts,
            }

    outputs = {
        "mart_segment_summary.csv": pd.DataFrame(summary_rows),
        "mart_monthly_demand.csv": pd.DataFrame(monthly_rows),
        "mart_employer_market.csv": pd.DataFrame(employer_rows),
        "mart_occupation_market.csv": pd.DataFrame(occupation_rows),
        "mart_salary_band.csv": pd.DataFrame(salary_rows),
        "mart_filing_pipeline.csv": pd.DataFrame(pipeline_rows),
        "mart_wage_level.csv": pd.DataFrame(wage_level_rows),
        "mart_employment_action.csv": pd.DataFrame(action_rows),
        "mart_geography.csv": pd.DataFrame(geography_rows),
    }
    PROCESSED.mkdir(parents=True, exist_ok=True)
    for filename, frame in outputs.items():
        frame.to_csv(PROCESSED / filename, index=False)

    validation = {
        "source_rows": source_rows,
        "rows_in_duplicate_case_groups": duplicate_rows,
        "latest_case_records": len(data),
        "unique_case_numbers_after_resolution": bool(data["case_number"].is_unique),
        "decision_dates_within_fy2025": bool(
            data["decision_date"].between("2024-10-01", "2025-09-30").all()
        ),
        "nonnegative_worker_positions": bool(data["total_worker_positions"].ge(0).all()),
        "bay_area_rows_are_california": bool(
            data.loc[data["is_bay_area"], "worksite_state"].eq("CA").all()
        ),
        "below_prevailing_valid_cases": int(data["is_below_prevailing"].sum()),
        "segment_count": len(segments),
    }
    (PROCESSED / "validation_results.json").write_text(
        json.dumps(validation, indent=2), encoding="utf-8"
    )

    payload = {
        "metadata": {
            "project": "TalentScope",
            "source": "U.S. Department of Labor, OFLC LCA disclosure data",
            "fiscal_year": "FY2025",
            "as_of": "2025-09-30",
            "source_rows": source_rows,
            "latest_case_records": len(data),
            "method_note": (
                "LCA filings are a specialized-labor demand proxy, not hires, vacancies, applicants, "
                "or a complete representation of the U.S. labor market."
            ),
        },
        "filters": {"job_families": FAMILY_ORDER, "markets": MARKET_ORDER},
        "segments": segments,
    }
    DASHBOARD_DATA.parent.mkdir(parents=True, exist_ok=True)
    DASHBOARD_DATA.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")

    connection = duckdb.connect(str(DATABASE))
    connection.register("latest_cases", data)
    connection.execute("create or replace table fct_lca_cases as select * from latest_cases")
    for filename, frame in outputs.items():
        table_name = filename.removesuffix(".csv")
        connection.register("mart_frame", frame)
        connection.execute(f"create or replace table {table_name} as select * from mart_frame")
    connection.close()

    print(json.dumps(validation, indent=2))
    print(f"Wrote {len(outputs)} marts, {DASHBOARD_DATA}, and {DATABASE}")


if __name__ == "__main__":
    main()
