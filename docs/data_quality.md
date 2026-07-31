# Data quality and case resolution

- Four official FY2025 quarterly workbooks contribute 596,552 disclosure rows.
- The quarterly schema renames `H-1B_DEPENDENT` after Q1; the preparation script
  explicitly reconciles that field.
- 1,731 case numbers appear more than once because a case can receive a later
  determination (for example, Certified followed by Certified–Withdrawn).
- Analytics resolve duplicates to the latest decision date, then use a documented
  status priority for same-day ties, producing 594,821 distinct latest cases.
- All retained decisions fall between October 1, 2024 and September 30, 2025.
- Wage units are annualized with Year ×1, Month ×12, Bi-weekly ×26, Week ×52,
  and Hour ×2,080. Compensation benchmarks use valid full-time floors and
  prevailing wages between $25,000 and $1,000,000.
- The nine-county Bay Area definition uses Alameda, Contra Costa, Marin, Napa,
  San Francisco, San Mateo, Santa Clara, Solano, and Sonoma. A documented city
  fallback is used only when county is missing.
- Personal and representative contact fields are never included in the analytical
  extract.
