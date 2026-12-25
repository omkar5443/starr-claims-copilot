# Changelog
## 2026-12-25 - Change request M7 (implemented; add the deployment date when shipped)
Why: Starr Health's new policy year. Applies to admissions from 2027-01-01; earlier claims keep the old rules.
- Day-care claim type: no room-rent cap; other deductions still apply.
- 15% non-network co-pay, total co-pay capped at 30%. Unknown network means query.
- Queue safety: a nullable column was added; stored results are not rewritten on upgrade.
