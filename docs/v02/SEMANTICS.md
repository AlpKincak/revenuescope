# v0.2 semantics boundaries (written before any v0.2 data was generated)

The Phase 3 families mention business situations that the existing representation may or may not express. This note
decides each one **before** generation, as ADR-0007 requires. The principle: no unsupported meaning is forced into the
existing schema, solver or grader. A situation that would need new semantics is either kept within what the current
representation means exactly, or left out of v0.2.

**The existing representation:**
- **Relation vocabulary (fixed):** `owns`, `reseller_for`, `end_customer_of`, `contracting_party_of`, `covered_by`,
  `supersedes`.
- **Validity:** half-open dates.
- **Rule operators:** `in_scope` (anchor, role, date basis, optional non-traversal), `channel` (direct or indirect,
  single hop), `active_on`, `superseded_on`, `agreement_in`, `created_on_or_before`, `created_after`, and `all`, `any`,
  `not`.

The canonical world is the single truth for all three conditions. C shows it resolved; A and B see its rendering into
application records.

## 1. Partial ownership and control thresholds

- **Current meaning:** `owns` is a binary control edge with validity dates.
- **v0.2 uses it as follows.**
  - A world states **one** control definition, majority ownership, identically in all three objectives.
  - Only controlled stakes become `owns` edges.
  - Minority stakes appear only in visible ownership registers, for example "holds 30% of …".
- **Consequences.**
  - A minority stake is not an `owns` fact. A model asserting `owns` for it states a false relationship, which agrees
    with the stated definition.
  - **Disclosed asymmetry:** C cannot show a minority stake, because the vocabulary has no relation for it, so
    minority-stake decoys exist only in A and B. C still contains every fact needed to answer.
- **Not supported, excluded from v0.2:**
  - thresholds that differ between objectives;
  - pro-rata (percentage-weighted) attribution;
  - an "any stake" scope.

  These would need an ownership-percentage attribute, a threshold operator in `rule_spec`, and grader support.

## 2. Conflicting sources of truth

- **Current meaning:** the canonical world is the truth. Visible records are renderings, and the validator does not
  require a CRM account's `parent_account` to match the ownership graph.
- **v0.2 uses it as follows.**
  - In some F5 worlds, the CRM hierarchy is a stale snapshot dated by its "last updated" note.
  - The finance ownership register and the corporate transactions are current.
  - Every objective in such a world names the authoritative source identically ("The finance ownership register and
    corporate transactions are the system of record for ownership").
- **Consequences:** no solver or schema change. C shows the resolved truth; A and B must apply the stated authority rule.
- **Not supported, excluded:** objectives that change which source is authoritative. That would need source-conditional
  truth.

## 3. Franchises and brand licensing

- **Current meaning:** there is no franchise or licence relation.
- **v0.2 uses it as follows:** franchisees and licensees are independent companies with brand-similar names and visible
  franchise agreements. They appear **only as decoys**; objectives scope to owned group companies, and say explicitly
  that franchisees are independent.
- **Not supported, excluded:** objectives that *include* franchisees. C could not determine franchise status, so the
  answer would not be determinable from C's facts.

## 4. Distribution tiers

- **Current meaning:** the indirect channel is a single hop: the contracting party has a `reseller_for` edge to the end
  customer, valid on the date.
- **v0.2 uses:** distributors and resellers as the contracting party with such an edge, including time-bounded
  agreements. Time-bounded edges are supported, because `reseller_for` validity dates are evaluated per date.
- **Not supported, excluded:** multi-tier chains (distributor → sub-reseller → customer) as scope criteria.

## 5. Identity: renames, rebrands, mergers and duplicates

- **Current meaning:** one canonical entity may have many observable aliases (`id_map` is many-to-one).
- **v0.2 uses:**
  - **Renames:** a CRM account titled with the new name, with "formerly …" text, and finance name-change notices; one
    canonical entity.
  - **Duplicates:** two observable records of one canonical financial record (for example a CRM opportunity and a
    finance booking that references it, or two CRM entries). The aliases map to one canonical ID, and existing
    duplicate-alias scoring applies.
  - **Mergers:** an acquisition (`owns` from the completion date).
- **Not supported, excluded:** an entity that splits into several canonical entities.

## 6. Renewals, expansions and cancellations

Supported as they are: the record types `renewal`, `amendment`, `contract_version` and `opportunity`, the statuses
including `cancelled`, `supersedes` for replacements, and `covered_by` for agreement scope.

## 7. Summary for authors

| Situation | v0.2 |
|---|---|
| Majority control with minority-stake decoys (one definition per world) | yes (C asymmetry disclosed) |
| Varying or proportional ownership thresholds | **no** |
| Stale CRM hierarchy with a stated, fixed system of record | yes |
| Objective-dependent system of record | **no** |
| Franchisees as decoys | yes |
| Franchise-inclusive scopes | **no** |
| Time-bounded single-hop channels | yes |
| Multi-tier channel scopes | **no** |
| Renames, duplicates, mergers as acquisitions | yes |
| Entity splits | **no** |
