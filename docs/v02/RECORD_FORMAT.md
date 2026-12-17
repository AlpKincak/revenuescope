# v0.2 record format: `tables-v1` (ADR-0007, amendment A1)

v0.2 shows business records to models as compact JSON tables instead of one full JSON object per record. The values
are the same; only the layout changes. v0.1.1 keeps its original rendering byte for byte.

## Where it applies

| Condition | v0.1.1 (`json`) | v0.2 (`tables-v1`) |
|---|---|---|
| A: tool results | `{"records": [ {...}, ... ], "next_cursor": ..., "error": ...}`; `get_record` returns `{"record": {...}}` | `{"error": ..., "next_cursor": ..., "tables": [ ... ]}`; `get_record` returns a table with one row |
| B: prompt | `[{"app": "crm", "records": [ {...}, ... ]}, ...]` | the same records as tables, preceded by one fixed line explaining tables |
| C: prompt | the oracle facts as one JSON object | metadata unchanged; each fact group as tables, preceded by one fixed line |

The search index and the accounting are unchanged. Search still matches record values, never the layout. A and B
show records in the same format, so the representation stays matched across conditions. The conditions differ only in
access: tools in A, every record in B, resolved facts in C.

## The format

```
[
{"app":"crm","record_type":"account","columns":["record_id","created_at","title","text","account_name","account_type","billing_city","industry","owner","parent_account"],"rows":[
["crm:acct_a7qgdo","2024-06-20T08:04:00Z","Birch Market","Retail company, Leeds. ...","Birch Market","customer","Leeds","retail","Tariq Price",null],
...
]},
...
]
```

**Tables:**
- A table holds the records of one application and record type that have exactly the same keys.
- The columns are the top-level keys in a fixed order (`record_id`, `created_at`, `title`, `text`), then the field
  names in sorted order.
- Each row is one record's values, in column order, as JSON values.

**Values:**
- Strings, integers, booleans, lists and nested objects are unchanged.
- `null` is a recorded empty value.
- A key that a record lacks is not a column of its table. A record with a different set of keys goes into a different
  table, so a missing field is never confused with `null` or `""`.

**Order:**
- Rows are in record-ID order.
- Tables are in application order (crm, slack, finance), then record type, then columns.
- The output depends only on the set of records.

**Layout and notes:**
- One row per line.
- Compact separators.
- No escaping beyond standard JSON.
- The fixed notes are `RECORDS_NOTE`, `FACTS_NOTE` and `TOOL_RESULTS_NOTE` in `revenuescope/runner/encoding.py`.
  The note for A is part of the environment card and of the tool descriptions.

## Equivalence and integrity checks (deterministic, in CI)

`tests/runner/test_encoding.py`, `tests/runner/test_v02_budgets.py`, check 8 of `revenuescope.datagen.checks`:

1. **Lossless:**
   - on every public development world, decoding the B data block gives back exactly the visible records;
   - decoding the C block gives back exactly the oracle facts, in order;
   - a synthetic case covers `null`, `""`, a missing field, a missing top-level key, strings that look like numbers,
     booleans, nested objects, quotes, brackets, newlines and non-ASCII text.
2. **No added information:**
   - every string in a rendering is a record value, a record key, an application or a record type, or one of the
     structural words `app`, `record_type`, `columns` and `rows`;
   - the rendering does not depend on input order;
   - field names that would clash with record keys are refused, not renamed.
3. **Grouping singles out nothing (check 8):**
   - every table that holds a hand-authored core record also holds background records;
   - every world, development and confidential, passes; no table holds only core records;
   - this follows from style parity (check 7), which already requires core field sets to appear in the background.
4. **A and B match:** for a set of calls on every development world, A's table results decode to exactly the records
   the `json` format returns, with the same record IDs, cursors, errors and trace.
5. **Conditions stay distinct:**
   - the A prompt contains no records;
   - the B data contains no oracle facts;
   - the C data contains resolved facts.
6. **v0.1.1 unchanged:**
   - the `json` format reproduces the original B rendering and tool messages byte for byte;
   - the pinned v0.1.1 tool-definition and card hashes still hold;
   - `scripts/reproduce.sh` re-grades every stored batch byte-identically.

## Measured sizes (largest world; tokens counted locally, nothing sent anywhere)

**Tokenizers:**
- tiktoken `o200k_base` (OpenAI GPT-4o/GPT-5 family) and `cl100k_base`;
- the published tokenizer files of DeepSeek-V3, Qwen2.5, GLM-4.5 and Mistral-Nemo.

These are **measurements** for models that use those tokenizers. Claude, Gemini and Kimi tokenizers are not public,
so for those models the counts are **estimates**. The earlier "characters ÷ 4" figures were estimates too, and they
were low: these records run about 3 characters per token.

| Set (records per world) | Format | B (o200k / cl100k / GLM / DeepSeek / Qwen / Mistral) | C (o200k … Mistral) |
|---|---|---|---|
| Frozen, about 1,160 (1,129–1,187) | `json` | 159.0k / 160.4k / 160.8k / 166.2k / 175.8k / 185.6k | 127.4k … 156.3k |
| Frozen, about 1,160 | **`tables-v1`** | **88.7k / 89.8k / 90.2k / 94.9k / 105.5k / 114.0k** | **60.3k … 84.3k** |
| Not adopted: about 1,000 (972–1,023) | `tables-v1` | 77.3k / 78.4k / 78.7k / 82.7k / 92.0k / 99.4k | 52.2k … 72.9k |
| Development, up to 954 | `tables-v1` | 73.0k / 73.4k / 73.7k / 78.0k / 86.1k / 93.8k | 47.7k … 66.6k |

**Savings from `tables-v1`:**
- B is about 45% smaller (median o200k 155.3k → 85.4k).
- C is about 53% smaller (123.5k → 58.5k).
- A's search pages are about 30% smaller, with smaller savings on the largest records.

The remaining size is mostly values that cannot be dropped:
- IDs: about 31% (9 tokens each);
- timestamps: about 20%;
- record text: about 19%.

A tab-separated layout saved only another 1%, so the format stays JSON, which models parse reliably.

**Size decision (ADR-0007, A2):**
- **Kept: the frozen worlds of about 1,160 records.** The largest B prompt is 88.7k tokens under o200k and 90.2k under
  GLM-4.5, within the 80–90k aim for 128k-context models.
- **Less efficient tokenizers** reach 95k (DeepSeek-V3), 105k (Qwen2.5) and 114k (Mistral-Nemo). Such models
  need a larger window; see the profile check in [BUDGETS.md](BUDGETS.md).
- **The about-1,000-record alternative** passes every check, with sweep margin 25/72. It is recorded here and was not
  adopted.

Reproduce:
- development worlds:
  `python -m revenuescope.diagnostics.token_budget --root datasets/v0.2 --counter tiktoken:o200k_base`;
- with the optional `tiktoken` and `tokenizers` packages, which are not project dependencies;
- the confidential worlds are measured the same way inside the confidential store, and only aggregates leave it
  (`datasets/v0.2/token-budget-summary.json`).
