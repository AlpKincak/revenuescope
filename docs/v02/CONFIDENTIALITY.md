# v0.2 confidentiality, freeze and commitment procedures (ADR-0007, P-5)

## What is confidential

The calibration and evaluation material:
- cores and build plan (with seeds);
- rendered worlds and oracle files;
- answer keys;
- gold-aware reports: validation suite, reachability, attribution;
- run outputs with tool results.

The public repository holds the generator, validators, runner, grader and diagnostics; the public development worlds,
whose seeds are public; and, at freeze, the commitment hash and aggregate validation statistics.

## Storage and access

- **Store:** a local git repository, `~/projects/revenuescope-confidential`.
  - It has no remote, no cloud sync and no CI; access is for Alp only.
  - Its README states the rules, and `ACCESS_LOG.md` records every access (date, who, what, why).
  - A private hosted repository can be added later only by a deliberate decision.
- **Building and checking** happen on Alp's machine, with the public code against the private root:
  - `python -m revenuescope.datagen.build --plan worlds.json --root .`
  - `checks --root .`
  - `reachability --dataset v0.2 --root .`
- **Isolation in runs:** the Valkyrie bundle builder reads the private root and writes only condition-specific
  model-visible inputs:
  - A: visible records;
  - B: the prompt;
  - C: the oracle prompt.

  Keys, rules, evidence sets, generation data and seeds are never bundled. The v0.2 pipeline test asserts this for
  every cell. Grading, attribution and reachability run locally.
- **Disclosed limits:**
  - evaluation inputs necessarily reach Valkyrie and the model provider when an approved run executes;
  - the cores were authored by Claude through Claude Code, so their content passed through Anthropic's API during
    authoring. This matters for interpreting results of Anthropic models.

## Backups

Encrypted `git bundle` archives (OpenSSL AES-256-CBC with PBKDF2, 600,000 iterations). The tool is OpenSSL because
`age` and `gpg` are not installed.

1. Run `git bundle create` of all refs, then `git bundle verify`.
2. Encrypt with a random 256-bit key file kept outside the store (`~/.config/revenuescope/confidential-backup.key`,
   mode 600). Alp keeps an offline copy of the key, for example in a password manager.
3. Record the SHA-256 of the bundle and of the encrypted file in `BACKUPS.md` in the store.
4. **Restore test:** decrypt to a temporary directory, then `git bundle verify`, clone, and compare the tree hash with
   `HEAD`.
5. Keep two copies on separate media (the store's `backups/`, ignored by git, plus one external copy made by Alp).

## Freeze and commitment

1. Generate the final calibration and evaluation worlds. Every world must pass the validation suite, and the P-7
   reachability rule must be satisfied on them. Rejected seeds are recorded in `worlds.json`.
2. Commit `index.json` in the store. It lists every world's manifest hash, and each manifest lists the hash of every
   file.
3. **Commitment:** publish `SHA-256(index.json)` and the dataset hash in the public repository
   (`datasets/v0.2/COMMITMENT.md`), together with:
   - the generator version and public code commit;
   - aggregate validation statistics (counts, family and difficulty distribution, checks passed, cap).

   Nothing else is published, apart from the aggregate prompt-size and token measurements in
   `datasets/v0.2/token-budget-summary.json`. The machine-readable `datasets/v0.2/freeze.json` repeats the hashes
   and adds the dataset protocol's hash and the development set's hash.

   **Status (2026-12-17): frozen.** World size was decided under ADR-0007, A2: the about-1,160-record worlds with
   `tables-v1`. The commitment is published with this change; the store holds the same record as `COMMITMENT.md`.
4. **Verification at release:** anyone can recompute the hashes from the released files and compare them with the
   commitment.
5. Any later change to a frozen world is a new version with a new commitment; it never silently replaces the
   committed one.

## Measurement and review material inside the store

- **Token counts:** prompt and token counts of confidential worlds are computed locally
  (`revenuescope.diagnostics.token_budget` with local tokenizer files). No record is sent to a token-counting
  service. Per-world reports stay in the store's `reports/`; only min, median and max leave it.
- **Review material:** the stratified review sample and the blind review packets (`review/` in the store;
  `revenuescope.datagen.review`) are confidential.
  - A practitioner may use them only on Alp's machine or a copy under a written confidentiality agreement.
  - Sending them to an AI reviewer needs separate approval (P-9).
- **Exposure to Anthropic during finalisation:** the Claude Code session that finalised v0.2 ran gold-aware scripts
  inside the store, and its context received only their aggregate outputs. Like the authoring disclosed above, that
  session runs through Anthropic's API.

## Release policy

Confidential until the first v0.2 report is published **and** (12 months have passed **or** a successor confidential
set exists). Then the cores, seeds, worlds and keys are released together, so the commitment can be verified.

## Leakage audit before every public push

- **Public commits:** checked by the push audit, which looks for secrets, private identities and newly exposed
  objects. Confidential world IDs (`pilot_*` and `heldout_*` names of v0.2), core keys and seeds must not appear.
- **CI:** CI logs only ever process public files.
- **Reports:** published aggregates must not quote records, objectives or keys of confidential worlds.
