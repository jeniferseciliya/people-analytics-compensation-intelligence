# TalentScope Workforce Intelligence

A people analytics and compensation intelligence portfolio project built from
**596,552 real U.S. Department of Labor disclosure records**. It resolves quarterly
case history, benchmarks annualized salary floors, maps Bay Area talent competition,
and turns regulatory filing operations into an interactive, evidence-aware dashboard.

![TalentScope dashboard](screenshots/dashboard-overview.png)

## The workforce question

Where is specialized talent demand concentrated, what compensation floors are
employers filing, and how should a recruiting or people-analytics team interpret
Bay Area market pressure without overstating the evidence?

The project uses LCA activity as a **hiring-demand proxy**. It never relabels filings
as job openings, applicants, offers, or hires, and it does not fabricate a candidate
pipeline that the source cannot support.

## What the analysis reveals

- 594,821 distinct cases remain after resolving repeated case numbers to their
  latest FY2025 determination.
- Certified filings cover 931,457 worker positions; 455,007 are categorized as
  new employment.
- The Bay Area median annualized salary floor is $172,931 across all role families,
  44.1% above the corresponding national all-role median.
- People & Talent has 2,607 certified positions nationally and a $84,760 median
  salary floor.
- Bay Area People & Talent has a $139,214 median salary floor—64.2% above its
  national role-family median—and 54.4% of positions sit with the top ten employers.
- Bay Area Data & Analytics contains 11,351 certified positions and a $165,000
  median salary floor.

## Workflow

```mermaid
flowchart LR
    A["DOL OFLC FY2025<br/>four quarterly workbooks"] --> B["Python privacy filter<br/>schema drift + annualization"]
    B --> C["Latest-case fact<br/>594,821 cases"]
    C --> D["dbt marts<br/>market · employer · compensation"]
    D --> E["Interactive people<br/>analytics dashboard"]
    D --> F["Evidence-locked<br/>AI decision brief"]
```

## Repository map

| Path | Purpose |
|---|---|
| `dashboard/` | Responsive, filterable workforce intelligence dashboard |
| `models/` | dbt staging, latest-case, compensation, and competition models |
| `tests/` | Case-grain, geography, wage-floor, and accepted-value checks |
| `sql/` | Stakeholder-facing case quality, compensation, demand, and concentration queries |
| `scripts/` | Official downloads, privacy-conscious preparation, and mart builds |
| `data/processed/` | Dashboard-ready aggregate marts and validation reports |
| `docs/` | Metric dictionary, findings, data quality, and AI review contract |

## Skills demonstrated

**People analytics, recruitment analytics, compensation benchmarking, workforce
planning, labor-market intelligence, SQL, dbt, DuckDB, Python, pandas, data-quality
testing, privacy-aware data modeling, dashboard design, and responsible AI-assisted
decision support.**

## Reproduce the project

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/download_source.py
.venv/bin/python scripts/prepare_lca_data.py
.venv/bin/python scripts/build_talent_mart.py
python -m http.server 8767 --directory dashboard
```

Open `http://localhost:8767`. To validate the SQL models, copy
`profiles.yml.example` to a dbt profiles directory and run `dbt build`.

## Validation

- Python preparation resolved 596,552 quarterly rows into 594,821 latest-case
  records with an explicit duplicate-determination rule.
- dbt build: **16/16 models and tests passed** with zero warnings or errors.
- Interactive job-family and market filters were exercised in a real browser.
- Desktop and mobile layouts were visually verified at 1,440px and 390px widths.
- Final clean-browser check: zero console errors or warnings.

## Analytical guardrails

- LCA filings represent specialty-labor certification activity, not the complete
  U.S. hiring market.
- `TOTAL_WORKER_POSITIONS` is a requested-position measure, not confirmed hires.
- Salary is the annualized filing lower bound for valid full-time records—not
  total compensation, realized pay, or an employee-level equity result.
- The dataset does not contain ATS stages, time-to-fill, candidate source, quality
  of hire, performance, retention, or protected demographic attributes.
- Employer and occupation mix can explain part of geographic differences; the
  dashboard does not make causal cost-of-living claims.

## Data source

U.S. Department of Labor, Employment and Training Administration, Office of
Foreign Labor Certification, FY2025 LCA disclosure files and record layout.
[Official performance data](https://www.dol.gov/agencies/eta/foreign-labor/performance).
