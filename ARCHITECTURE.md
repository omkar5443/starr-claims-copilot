# Architecture

```mermaid
flowchart LR
  U[Upload or eval hook] --> Q[(SQLite queue)]
  Q --> V[Vision model per page]
  V --> M[Merge fields]
  M --> F[Fraud checks]
  F --> R[Versioned rules]
  C[SOAP core] -- policy --> R
  R --> W[Officer workbench]
  W -- decision --> C
  W --> A[(Audit log)]
```

## Data model
- `claims(id, cid, policy, status, result JSON, tries, created, done, network)`
- `audit(ts, id, actor, event)`
- `bills(bill, cid)` for duplicate detection
- Files: `data/<id>/`

## Trade-offs
- The model only copies what is on a page. Amounts, ages and decisions are computed in code, so each number can be traced.
- A local model keeps inference on the machine, at the cost of speed and accuracy.
- SQLite with one worker is simple but will not handle 40,000 claims a month.
- Rules are selected by admission date, so earlier claims keep the old rules.
- Core pushes use a RequestId from claim, decision and amount, so a repeat is not submitted twice.

## Discovery: questions to confirm with Starr Health
Which claim types and plans dominate, where officers lose time, how network hospitals are listed, and who may override.

## Rollout plan: pilot with 5 officers
1. Week 1: shadow mode. Officers decide as usual; compare afterwards.
2. Weeks 2-3: officers use suggestions and approve every claim.
3. Week 4: review and decide whether to widen.

Success metrics (proposed targets): field accuracy at least 95%, payable amount matching the officer on 90% of claims, median turnaround under 1 day, override rate falling week on week, no wrong payment without human approval.

## Risks
| Risk | Mitigation |
|---|---|
| Misread handwriting or photos | Source links, query when fields are missing, officer approval |
| False fraud flags | Flags only route to an officer; track false positives |
| Instructions hidden in documents | Model output is data only; rules decide |
| Core system slow or busy | Retries, idempotent submission |
| Officers trusting suggestions blindly | Sampled second review |

## Data residency
Pilot and production: application, database, files and model on servers in India (on-prem or an Indian cloud region), with no external AI APIs. The current demo runs on a laptop in India but is exposed through ngrok, which does not meet this target.
