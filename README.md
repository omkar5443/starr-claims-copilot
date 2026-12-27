# Starr Claims Copilot

Reads claim documents, applies policy rules in code, flags problems and sends the officer's decision to the SOAP core.

- Live link: https://throng-tarmac-preheated.ngrok-free.dev
- Test login: username `officer1`, password `Dec@2606`

## Setup (macOS)
    brew install python@3.12
    # install Ollama from https://ollama.com, open it, then:
    ollama pull qwen2.5vl:7b
    python3.12 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env        # set WORKBENCH_PASSWORD
    uvicorn app.main:app

`EVAL_ENABLED=1` turns on `POST /api/eval/claims`.
Tests: `python -m unittest`. Gold set: unzip the claims pack into `pack/`, then `python -m scripts.evaluate`.

## Feature status
| Item | Status |
|---|---|
| Upload, queue, retries | Working; progress is shown as status only |
| Extraction and page type | Working; checked end to end on CLM001 only |
| Deterministic rules with clause numbers | Working |
| LLM clause reasoning with policy text citations | Not built |
| Fraud checks | Basic; not measured on planted cases |
| Workbench | Source page links (no highlighting), decisions logged, average turnaround |
| SOAP core | Policy lookup, decision push and status check verified on the sandbox |
| Change request (day-care, non-network co-pay) | Implemented; network is set by hook or officer, not looked up from the hospital |
| Full 20-claim evaluation, cost and per-step latency | Not done |

## Evaluation
CLM001: approve, Rs 51,300, matching the gold set. Diagnosis was read as "Dengue fever (A90)" against "Dengue fever". One claim is not an accuracy measure.

Change request, rules-level cases (not document extraction):

| Case | Expected | Before | After |
|---|---|---|---|
| Day-care, no room cap | 30000 | 15000 | 30000 |
| Non-network senior, 30% cap | 35000 | 40000 | 35000 |
| Non-network smart 61+ | 37500 | 45000 | 37500 |
| Day-care and non-network | 25500 | 15000 | 25500 |
| Day before cut-off | 50000 | 50000 | 50000 |
| On cut-off date | 42500 | 50000 | 42500 |

Correct: 1/6 before, 6/6 after. Reproduce with `python -m scripts.evaluate_change`.

## Known limitations
- One shared password; the username is whatever is typed.
- The eval hook has no authentication when enabled and downloads any http(s) URL.
- One worker on a laptop; a claim takes minutes.
- The "approve" threshold (98% of billed) was inferred from a few gold cases.
- The live link passes through ngrok, which may route outside India.

## AI usage log
| Date | What Claude (AI assistant) did |
|---|---|
| 23-24 Dec | Generated the initial code and folder layout, helped with setup, fixed amount parsing |
| 25 Dec | Wrote the SOAP adapter, change request, tests, age and fraud-check fixes, and drafted these documents |

I ran the app, reported errors and tested the fixes on my machine.

## Bonus: officer chat
On a claim page, "Ask about this claim" answers from the data extracted from that claim. It cannot change amounts or decisions. Added 27 Dec with Claude.
