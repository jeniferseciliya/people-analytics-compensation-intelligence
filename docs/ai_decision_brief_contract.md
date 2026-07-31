# AI-assisted talent brief contract

An LLM may convert a selected dashboard segment into a concise workforce-planning
brief, but the analytical layer remains deterministic and reviewable.

## Allowed inputs

- Segment name and market
- Certified position and new-employment proxy counts
- Salary-floor quartiles and prevailing-wage premium
- Employer concentration, filing outcomes, and processing time
- The limitations in `docs/metric_dictionary.md`

## Required behavior

1. Cite the exact dashboard metric behind every numerical claim.
2. Use “filing,” “position,” and “demand proxy”; never relabel them as applicants,
   openings, offers, or hires.
3. Separate observed evidence from hypotheses and recommended follow-up.
4. Preserve the foreign-labor and occupation-mix limitations.
5. Require a human analyst to approve the final brief.

## Prohibited behavior

- Calculating replacement metrics from raw rows
- Inferring protected characteristics or individual compensation fairness
- Naming a causal explanation for salary or volume differences
- Recommending employment decisions about a person
