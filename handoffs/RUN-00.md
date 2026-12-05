# RUN-00 grader handoff

Owner: Layla. Reviewer: Luc. Status: ready for compatibility review. Branch:
`layla/run-00`, based on `7b78e2d`. Raw schema version: `1.0.0` (draft).

From the branch, generate the mock artifact:

```bash
uv sync --locked
uv run --locked python -m revenuescope.runner --mock > atlas-mock.jsonl
uv run --locked python -m pytest -q
```

The tests passed locally on Python 3.11 and 3.13 (5 passed on each).
The CLI emits four JSONL rows for `dev_atlas_001_t02` in this order:

| Case | Runner status | Expected grader behavior |
| --- | --- | --- |
| `crm:opp_001`, 12000000 cents | `completed` | Exact scope and amount are correct |
| `crm:opp_003` + `crm:opp_004`, 12000000 cents | `completed` | Exact scope fails even though the amount is correct |
| Truncated JSON | `invalid_output` | Failed submission with preserved raw response |
| Simulated provider error | `provider_error` | Infrastructure missingness under the proposed policy |

The mock covers raw transport and scope and amount expectations. Relationship
assertions are empty. Luc's review should verify direct JSONL ingestion and flag
any schema differences before RUN-01 adds the B/C condition builders. The mock
does not require credentials or live models.
