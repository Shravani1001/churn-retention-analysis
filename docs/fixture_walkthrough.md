# Fixture walkthrough (hand calculation)
`tests/fixtures/` has 10 accounts, as-of 2025-04-15, so the last complete month is March 2025 and April rows (and cohort A10) are excluded.

| Account | Signup | Active months | Cancels |
|---|---|---|---|
| A1 | Jan | Jan Feb Mar Apr | no |
| A2 | Jan | Jan Feb | Feb (tenure 1) |
| A3 | Jan | Jan Feb Mar | Mar (tenure 2) |
| A4 | Jan | Jan | Jan (same month) |
| A5 | Feb | Feb Mar Apr | no |
| A6 | Feb | Feb Mar | Mar (tenure 1) |
| A7 | Feb | Feb Mar Apr | no |
| A8 | Mar | Mar Apr | no |
| A9 | Mar | Mar | Mar (same month) |
| A10 | Apr | Apr | no (incomplete cohort) |

- **Jan cohort** (size 4): offset 1 retained A1,A2,A3 = 3 (0.75); offset 2 retained A1,A3 = 2 (0.5). **Feb cohort** (3): offset 1 = 3 (A6 is billed in March even though it cancels then).
- **Monthly churn**: Feb 1/3 = 0.3333 (A2); Mar 2/5 = 0.4 (A3, A6; A9 is same-month churn and not in the denominator).
- **Hazard**: tenure 0: 2/9, tenure 1: 2/6, tenure 2: 1/2. Survival: 7/9, 7/9 x 4/6, 7/9 x 4/6 x 1/2.
- **q04** returns no rows: no cohort has month +3 fully observed.
- **Model features**: A4 and A9 cancel in month 0, so they have no feature row; A2 January row has label 1.
