"""Unit tests for the reference solver with hand-written expectations."""

from revenuescope.solver.rules import World, assertion_is_true, solve, valid_on


def _world(records, rels):
    ents = sorted({x for r in rels for x in (r[0], r[2]) if x.startswith("E")} |
                  {r[k] for r in records for k in ("end_customer_id", "contracting_party_id")})
    full = []
    for r in records:
        base = {"agreement_id": None, "valid_from": None, "valid_to": None, "status": "open",
                "record_type": "opportunity", "created_date": "2026-01-01"}
        base.update(r)
        full.append(base)
    edges = [{"source_id": s, "relation_type": t, "target_id": d, "valid_from": vf, "valid_to": vt}
             for s, t, d, vf, vt in rels]
    return {"entities": [{"id": e, "name": e, "entity_type": "company"} for e in ents],
            "financial_records": full, "relationships": edges}


def test_half_open_validity():
    assert valid_on("2026-06-15", None, "2026-06-15")
    assert not valid_on("2026-06-15", None, "2026-06-14")
    assert not valid_on(None, "2026-04-01", "2026-04-01")
    assert valid_on(None, "2026-04-01", "2026-03-31")
    assert valid_on(None, None, "1999-01-01")


def test_multi_hop_temporal_scope():
    w = World(_world([], [("E001", "owns", "E002", None, None), ("E002", "owns", "E003", "2026-06-15", None)]))
    assert w.scope("E001", "2026-06-14") == {"E001", "E002"}
    assert w.scope("E001", "2026-06-15") == {"E001", "E002", "E003"}


def test_at_creation_vs_current():
    rels = [("E001", "owns", "E002", "2026-06-15", None), ("E001", "owns", "E003", None, "2026-04-01")]
    recs = [dict(id="D001", end_customer_id="E002", contracting_party_id="E002", value_usd_cents=100, created_date="2026-03-01"),
            dict(id="D002", end_customer_id="E002", contracting_party_id="E002", value_usd_cents=200, created_date="2026-06-15"),
            dict(id="D003", end_customer_id="E003", contracting_party_id="E003", value_usd_cents=400, created_date="2026-01-20"),
            dict(id="D004", end_customer_id="E003", contracting_party_id="E003", value_usd_cents=800, created_date="2026-04-01")]
    world = _world(recs, rels)
    base = {"record_types": ["opportunity"], "status_in": ["open"]}
    cur = solve(world, "2026-10-01", {**base, "predicate": {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}})
    assert cur.included_canonical_ids == ["D001", "D002"] and cur.total_usd_cents == 300
    at = solve(world, "2026-10-01", {**base, "predicate": {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "created_date"}}})
    assert at.included_canonical_ids == ["D002", "D003"] and at.total_usd_cents == 600


def test_channel_and_supersession():
    rels = [("E001", "owns", "E002", None, None), ("E009", "reseller_for", "E002", None, None),
            ("D003", "supersedes", "D001", "2026-03-01", None)]
    recs = [dict(id="D001", end_customer_id="E002", contracting_party_id="E002", value_usd_cents=1),
            dict(id="D002", end_customer_id="E002", contracting_party_id="E009", value_usd_cents=2),
            dict(id="D003", end_customer_id="E002", contracting_party_id="E002", value_usd_cents=4)]
    world = _world(recs, rels)
    base = {"record_types": ["opportunity"], "status_in": ["open"]}
    direct = solve(world, "2026-10-01", {**base, "predicate": {"channel": {"kind": "direct", "anchor": "E001", "as_of": "reporting_date"}}})
    assert direct.included_canonical_ids == ["D001", "D003"]
    indirect = solve(world, "2026-10-01", {**base, "predicate": {"channel": {"kind": "indirect", "anchor": "E001", "as_of": "reporting_date"}}})
    assert indirect.included_canonical_ids == ["D002"]
    live = solve(world, "2026-10-01", {**base, "predicate": {"not": {"superseded_on": "reporting_date"}}})
    assert live.included_canonical_ids == ["D002", "D003"]
    before = solve(world, "2026-02-28", {**base, "predicate": {"not": {"superseded_on": "reporting_date"}}})
    assert before.included_canonical_ids == ["D001", "D002", "D003"]


def test_assertion_truth_policy():
    w = World(_world([], [("E001", "owns", "E002", None, None), ("E002", "owns", "E003", "2026-06-15", None)]))
    assert assertion_is_true(w, {"source_id": "E001", "relation_type": "owns", "target_id": "E002", "valid_from": None, "valid_to": None})
    # transitive unqualified ownership is accepted
    assert assertion_is_true(w, {"source_id": "E001", "relation_type": "owns", "target_id": "E003", "valid_from": None, "valid_to": None})
    # wrong direction is false
    assert not assertion_is_true(w, {"source_id": "E003", "relation_type": "owns", "target_id": "E002", "valid_from": None, "valid_to": None})
    # wrong qualifier is false; exact qualifier is true
    assert not assertion_is_true(w, {"source_id": "E002", "relation_type": "owns", "target_id": "E003", "valid_from": "2026-06-14", "valid_to": None})
    assert assertion_is_true(w, {"source_id": "E002", "relation_type": "owns", "target_id": "E003", "valid_from": "2026-06-15", "valid_to": None})


def test_adr0003_dated_semantics():
    """ADR-0003: undated = holds on the reporting date; dated = exact direct edge; path overlap required."""
    w = World(_world([], [("E001", "owns", "E002", "2026-03-15", None),
                          ("E002", "owns", "E003", None, "2026-08-01"),
                          ("E001", "owns", "E004", None, "2026-04-01")]))
    a = lambda s, t, vf=None, vt=None: {"source_id": s, "relation_type": "owns", "target_id": t, "valid_from": vf, "valid_to": vt}
    # undated, still owned on the reporting date -> true
    assert assertion_is_true(w, a("E001", "E002"), "2026-10-01")
    # undated, ownership ended before the reporting date -> false (was true under legacy policy)
    assert not assertion_is_true(w, a("E001", "E004"), "2026-10-01")
    assert assertion_is_true(w, a("E001", "E004"))  # legacy: true on some date
    # transitive path: valid together only in [2026-03-15, 2026-08-01)
    assert assertion_is_true(w, a("E001", "E003"), "2026-05-10")
    assert not assertion_is_true(w, a("E001", "E003"), "2026-10-01")
    # dated: exact endpoint match on a direct edge; null endpoint is a wildcard
    assert assertion_is_true(w, a("E001", "E004", None, "2026-04-01"), "2026-10-01")
    assert assertion_is_true(w, a("E001", "E002", "2026-03-15", None), "2026-10-01")
    assert not assertion_is_true(w, a("E001", "E002", "2026-03-14", None), "2026-10-01")
    # dated transitive ownership is not accepted
    assert not assertion_is_true(w, a("E001", "E003", "2026-03-15", "2026-08-01"), "2026-05-10")
