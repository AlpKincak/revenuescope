"""Score stored outputs against private keys; never solve business inclusion rules.

Policy is a reviewable local draft, not ratification of the shared contract.
No timestamps enter scores. The caller owns immutable inputs and retry selection.
"""

import hashlib
import json
from jsonschema import Draft202012Validator, FormatChecker

from .relationships import RelationshipTruth, is_iso_date, matches_qualifiers


GRADER_VERSION = "0.2.0-draft"
POLICY = {
    "id": "luc-validity-only-adr-0003",
    "evidence": "existing sources; retrieved in A; semantic support diagnostic only",
    "aliases": "deduplicate for scope; harmless duplicates allowed; wrong total fails strict",
    "missingness": "provider_error/harness_error excluded; invalid/timeout/budget fail",
    "empty_precision": 1,
    "empty_recall": 1,
    "empty_relationship_precision": 1,
    "empty_required_relationship_recall": 1,
    "relationship_qualifiers": "ADR-0003: graph null unbounded; assertion/key null wildcard; undated as of reporting_date; dated direct only",
}
RELATION_TYPES = {
    "owns", "reseller_for", "end_customer_of", "contracting_party_of",
    "assigned_to", "covered_by", "supersedes",
}
INFRASTRUCTURE = {"provider_error", "harness_error"}
MODEL_FAILURES = {"invalid_output", "timeout", "budget_exhausted"}
EDGE_FIELDS = ("source_id", "relation_type", "target_id", "valid_from", "valid_to")
ID_SCHEMA = {"type": "string", "minLength": 1}
IDS_SCHEMA = {"type": "array", "items": ID_SCHEMA}
DATE_SCHEMA = {"anyOf": [{"type": "string", "format": "date"}, {"type": "null"}]}
SUBMISSION_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["included_record_ids", "total_usd_cents", "evidence_record_ids",
                 "task_relevant_relationships"],
    "properties": {
        "included_record_ids": IDS_SCHEMA,
        "total_usd_cents": {"type": "integer", "minimum": 0},
        "evidence_record_ids": IDS_SCHEMA,
        "task_relevant_relationships": {
            "type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": [*EDGE_FIELDS, "supporting_record_ids"],
                "properties": {
                    "source_id": ID_SCHEMA, "relation_type": ID_SCHEMA,
                    "target_id": ID_SCHEMA, "valid_from": DATE_SCHEMA,
                    "valid_to": DATE_SCHEMA, "supporting_record_ids": IDS_SCHEMA,
                },
            },
        },
    },
}
SUBMISSION_VALIDATOR = Draft202012Validator(SUBMISSION_SCHEMA, format_checker=FormatChecker())


class ArtifactError(ValueError):
    """Invalid grader input is a pipeline error, not a failed model task."""


def stable_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def digest(value):
    return hashlib.sha256(stable_json(value).encode("utf-8")).hexdigest()


def strict_loads(raw):
    def constant(value):
        raise ValueError(f"Non-JSON constant: {value}")

    def unique(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise ValueError(f"Duplicate JSON key: {name}")
            result[name] = value
        return result

    return json.loads(raw, parse_constant=constant, object_pairs_hook=unique)


def _ids(value):
    return isinstance(value, list) and all(isinstance(i, str) and i for i in value)


def _integer(value):
    return type(value) is int and value >= 0


def _edge(value):
    return tuple(value[field] for field in EDGE_FIELDS)


def _dates_valid(edge):
    start, end = edge[3:]
    return (all(value is None or is_iso_date(value) for value in (start, end))
            and (start is None or end is None or start < end))


def _prepare(key, id_map, graph, visibility, condition, reporting_date):
    """Fail loudly on unusable private inputs rather than manufacture scores."""
    if key.get("schema_version") != "1.0.0" or graph.get("schema_version") != "1.0.0":
        raise ArtifactError("Unsupported private schema_version")
    if graph.get("environment_id") != key.get("environment_id"):
        raise ArtifactError("Private graph/key environment mismatch")
    values = {}
    for record in graph["financial_records"]:
        rid, value = record["id"], record["value_usd_cents"]
        if rid in values or not _integer(value):
            raise ArtifactError("Duplicate financial record or invalid integer cents")
        values[rid] = value
    objects = {entity["id"] for entity in graph["entities"]} | values.keys()
    if len(objects) != len(graph["entities"]) + len(values):
        raise ArtifactError("Duplicate canonical object ID")
    mappings = {}
    if isinstance(id_map, dict):
        if id_map.get("environment_id") != key["environment_id"] or id_map.get("schema_version") != "1.0.0":
            raise ArtifactError("ID map environment/version mismatch")
        mapping_rows = id_map["mappings"]
    else:
        mapping_rows = id_map
    for row in mapping_rows:
        local, canonical, kind = row["local_id"], row["canonical_id"], row["kind"]
        if local in mappings or canonical not in objects:
            raise ArtifactError("Duplicate alias or unknown canonical mapping")
        if kind not in {"entity", "financial_record"} or (kind == "financial_record") != (canonical in values):
            raise ArtifactError("Incorrect identity mapping kind")
        mappings[local] = (canonical, kind)
    truth = set(key["included_canonical_ids"])
    eligible = set(key["eligible_record_ids"])
    if (len(truth) != len(key["included_canonical_ids"])
            or len(eligible) != len(key["eligible_record_ids"])
            or not truth <= eligible <= values.keys()):
        raise ArtifactError("Invalid private truth/eligible universe")
    declared_gross = key["eligible_universe_usd_cents"]
    if not _integer(declared_gross) or sum(values[i] for i in eligible) != declared_gross:
        raise ArtifactError("Private eligible universe amount does not match record values")
    if not _integer(key["total_usd_cents"]) or sum(values[r] for r in truth) != key["total_usd_cents"]:
        raise ArtifactError("Private key amount does not match selected record values")
    sources = set(visibility["source_ids"])
    visible_objects = set(visibility["object_ids"])
    visible_financial = set(visibility["financial_record_ids"])
    for local in visible_objects:
        if local not in mappings:
            # A canonical ID is accepted only if explicitly visible.
            if local not in objects:
                raise ArtifactError(f"No identity mapping for visible object: {local}")
            mappings[local] = (local, "financial_record" if local in values else "entity")
    if not visible_financial <= visible_objects or any(mappings[i][1] != "financial_record" for i in visible_financial):
        raise ArtifactError("Invalid visible financial-object allowlist")
    graph_edges = set()
    for assertion in graph["relationships"]:
        edge = _edge(assertion)
        if edge[0] not in objects or edge[2] not in objects or edge[1] not in RELATION_TYPES or not _dates_valid(edge):
            raise ArtifactError("Invalid ground-truth relationship")
        graph_edges.add(edge)
    groups = []
    relevant = set()
    relationship_truth = None
    if reporting_date is not None:
        relationship_truth = RelationshipTruth(graph_edges, reporting_date)
        requirement_ids = set()
        for group in key["required_relationship_groups"]:
            if group["requirement_id"] in requirement_ids or not group["alternatives"]:
                raise ArtifactError("Invalid required relationship group")
            requirement_ids.add(group["requirement_id"])
            alternatives = [set(map(_edge, alternative)) for alternative in group["alternatives"]]
            if any(not alternative for alternative in alternatives):
                raise ArtifactError("Empty required relationship alternative")
            groups.append(alternatives)
            relevant.update(set().union(*alternatives))
        relevant.update(map(_edge, key.get("optional_relationships", [])))
        if any(not _dates_valid(edge) or not relationship_truth.is_true(edge) for edge in relevant):
            raise ArtifactError("Key relationship annotation is false under ADR-0003")
    evidence_sets = key["oracle_sufficient_evidence_sets" if condition == "C" else "sufficient_evidence_sets"]
    if not evidence_sets or any(not _ids(s) or not set(s) <= sources for s in evidence_sets):
        raise ArtifactError("Missing/unknown condition-specific sufficient evidence sets")
    support = {}
    for annotation in graph.get("relationship_support", []):
        edge = _edge(annotation)
        routes = [set(s) for s in annotation["sufficient_support_sets"]]
        if edge not in graph_edges or not routes or any(not route or not route <= sources for route in routes):
            raise ArtifactError("Invalid condition-specific support annotation")
        support[edge] = routes
    return values, truth, eligible, mappings, relationship_truth, groups, relevant, support


def _validate_run(run, key):
    required = {"schema_version", "run_id", "attempt_index", "batch_id", "environment_id",
                "task_id", "pair_group_id", "condition", "model_id", "repeat_index", "status",
                "started_at", "finished_at", "submission_raw", "submission_parsed", "tool_trace",
                "usage", "error"}
    if set(run) != required:
        raise ArtifactError("Raw artifact fields do not match the draft run contract")
    if run["schema_version"] != "1.0.0" or run["condition"] not in {"A", "B", "C"}:
        raise ArtifactError("Unsupported run schema_version/condition")
    for field in ("run_id", "batch_id", "environment_id", "task_id", "pair_group_id", "model_id"):
        if not isinstance(run[field], str) or not run[field]:
            raise ArtifactError(f"Invalid raw field: {field}")
    if not _integer(run["attempt_index"]) or not _integer(run["repeat_index"]):
        raise ArtifactError("Invalid attempt/repeat index")
    if run["status"] not in {"completed"} | INFRASTRUCTURE | MODEL_FAILURES:
        raise ArtifactError("Unsupported raw status")
    if (run["environment_id"], run["task_id"]) != (key["environment_id"], key["task_id"]):
        raise ArtifactError("Raw run does not join to the supplied private key")
    if run["pair_group_id"] != run["environment_id"]:
        raise ArtifactError("Core contrast pair_group_id must equal environment_id")
    if not isinstance(run["tool_trace"], list):
        raise ArtifactError("tool_trace must be an array")
    if run["status"] != "completed" and run["submission_parsed"] is not None:
        raise ArtifactError("Non-completed run cannot contain an accepted submission")
    if run["status"] == "completed":
        if not isinstance(run["submission_raw"], str):
            raise ArtifactError("Completed run requires preserved submission_raw")
        try:
            decoded = strict_loads(run["submission_raw"])
        except ValueError as exc:
            raise ArtifactError("Completed raw response is not strict JSON") from exc
        if stable_json(decoded) != stable_json(run["submission_parsed"]):
            raise ArtifactError("submission_raw and submission_parsed disagree")


def grade(run, key, id_map, graph, condition_visibility, *, reporting_date=None, score_relationships=True):
    """Return a deterministic score row. Inputs are never mutated.

    The final three inputs are private grader context, never model prompts.
    A/B accept only visible local IDs; C accepts explicitly exposed canonical IDs.
    Obtain reporting_date from the matching public task when scoring relationships.
    """
    _validate_run(run, key)
    if score_relationships and not is_iso_date(reporting_date):
        raise ArtifactError("ADR-0003 requires the public task reporting_date (YYYY-MM-DD)")
    if not score_relationships:
        reporting_date = None
    values, truth, eligible, mappings, relationship_truth, groups, relevant, support = _prepare(
        key, id_map, graph, condition_visibility, run["condition"], reporting_date
    )
    result = {field: run[field] for field in (
        "schema_version", "run_id", "attempt_index", "batch_id", "environment_id", "task_id",
        "pair_group_id", "model_id", "condition", "repeat_index", "status",
    )}
    result.update({
        "grader_version": GRADER_VERSION, "policy_id": POLICY["id"],
        "input_hash": digest({"run": run, "key": key, "id_map": id_map, "graph": graph,
                              "condition_visibility": condition_visibility, "policy": POLICY,
                              "reporting_date": reporting_date, "score_relationships": score_relationships}),
        "relationship_metrics_status": "adr_0003" if score_relationships else "scope_only",
        "operational_category": "infrastructure_missing" if run["status"] in INFRASTRUCTURE else "model_attempt",
        "exact_scope": None, "strict_success": None, "precision": None, "recall": None,
        "f1": None, "numerical_correct": None, "gross_scope_error_cents": None,
        "normalized_scope_error": None, "included_canonical_ids": None,
        "expected_canonical_ids": sorted(truth), "eligible_canonical_ids": sorted(eligible),
        "missing_ids": None, "extra_ids": None, "invalid_ids": [], "duplicate_ids": [],
        "evidence_valid": None, "evidence_complete": None, "evidence_partial_coverage": None,
        "required_relationship_recall": None, "factual_relationship_precision": None,
        "false_relationship_rate": None, "irrelevant_assertion_count": None,
        "invalid_assertion_count": None, "distinct_assertion_count": None,
        "evidence_supported_relationship_accuracy": None, "audited_assertion_count": 0,
        "unsupported_assertions": [], "unretrieved_evidence_ids": [],
        "invalid_evidence_ids": [], "cited_evidence_ids": [], "retrieved_source_ids": [],
        "schema_valid": None, "validation_errors": [], "failure_tags": [],
    })

    def finish():
        result["failure_tags"] = sorted(set(result["failure_tags"]))
        result["score_hash"] = digest(result)
        return result

    if run["status"] in INFRASTRUCTURE:
        result["failure_tags"] = ["infrastructure_missing"]
        return finish()
    if run["status"] in MODEL_FAILURES:
        result.update(exact_scope=False, strict_success=False, schema_valid=False)
        result["failure_tags"] = [run["status"]]
        return finish()

    answer = run["submission_parsed"]
    errors = sorted((f"{'/'.join(map(str, error.absolute_path)) or '$'}: {error.message}"
                     for error in SUBMISSION_VALIDATOR.iter_errors(answer)))
    if isinstance(answer, dict) and type(answer.get("total_usd_cents")) is not int:
        errors.append("total_usd_cents: monetary value must be an integer, not bool/float")
    result["schema_valid"] = not errors
    result["validation_errors"] = errors
    if not isinstance(answer, dict):
        result.update(exact_scope=False, strict_success=False)
        result["failure_tags"] = ["invalid_output"]
        return finish()
    amount = answer.get("total_usd_cents")
    result["numerical_correct"] = _integer(amount) and amount == key["total_usd_cents"]
    financial_ids = set(condition_visibility["financial_record_ids"])
    object_ids = set(condition_visibility["object_ids"])
    source_ids = set(condition_visibility["source_ids"])
    retrieved = set()
    if run["condition"] == "A":
        for entry in run["tool_trace"]:
            if not isinstance(entry, dict) or not _ids(entry.get("result_record_ids")):
                raise ArtifactError("Trace requires explicit result_record_ids, including []")
            if not set(entry["result_record_ids"]) <= source_ids:
                raise ArtifactError("Tool trace contains an unknown source ID")
            if not entry.get("error") and entry.get("tool_name") in {
                "search_crm", "search_slack", "search_finance", "get_record",
            }:
                retrieved.update(entry["result_record_ids"])
    else:
        # B/C contexts explicitly declare all supplied sources. No trace is fabricated.
        retrieved = source_ids.copy()
    result["retrieved_source_ids"] = sorted(retrieved)
    routes = [set(route) for route in key[
        "oracle_sufficient_evidence_sets" if run["condition"] == "C" else "sufficient_evidence_sets"
    ]]
    result["evidence_complete"] = any(route <= retrieved for route in routes)
    result["evidence_partial_coverage"] = max(
        len(route & retrieved) / len(route) if route else 1.0 for route in routes
    )
    raw_ids = answer.get("included_record_ids")
    prediction = None
    invalid = set()
    if _ids(raw_ids):
        invalid.update(set(raw_ids) - financial_ids)
        if not invalid:
            canonical = [mappings[i][0] for i in raw_ids]
            prediction = set(canonical)
            seen = set()
            for local, canonical_id in zip(raw_ids, canonical):
                if canonical_id in seen:
                    result["duplicate_ids"].append(local)
                seen.add(canonical_id)
    if prediction is not None:
        overlap = len(prediction & truth)
        error = sum(values[i] for i in prediction ^ truth)
        denominator = sum(values[i] for i in eligible)
        result.update(
            included_canonical_ids=sorted(prediction), missing_ids=sorted(truth - prediction),
            extra_ids=sorted(prediction - truth),
            precision=overlap / len(prediction) if prediction else 1.0,
            recall=overlap / len(truth) if truth else 1.0,
            f1=2 * overlap / (len(prediction) + len(truth)) if prediction or truth else 1.0,
            gross_scope_error_cents=error,
            normalized_scope_error=error / denominator if denominator else None,
        )

    cited = set()
    evidence_shape = _ids(answer.get("evidence_record_ids"))
    if evidence_shape:
        cited.update(answer["evidence_record_ids"])
    submitted = answer.get("task_relevant_relationships")
    assertions_shape = isinstance(submitted, list)
    distinct = {}
    invalid_assertions = set()
    if assertions_shape:
        edge_validator = Draft202012Validator(
            SUBMISSION_SCHEMA["properties"]["task_relevant_relationships"]["items"],
            format_checker=FormatChecker(),
        )
        for assertion in submitted:
            if not edge_validator.is_valid(assertion):
                invalid_assertions.add(stable_json(assertion))
                continue
            cited.update(assertion["supporting_record_ids"])
            edge = _edge(assertion)
            bad_objects = {edge[0], edge[2]} - object_ids
            invalid.update(bad_objects)
            if bad_objects or edge[1] not in RELATION_TYPES or not _dates_valid(edge):
                invalid_assertions.add(stable_json({field: assertion[field] for field in EDGE_FIELDS}))
                continue
            normalized = (mappings[edge[0]][0], edge[1], mappings[edge[2]][0], edge[3], edge[4])
            distinct.setdefault(normalized, set()).update(assertion["supporting_record_ids"])
    bad_sources = cited - source_ids
    unobserved = cited - retrieved if run["condition"] == "A" else set()
    invalid.update(bad_sources)
    result.update(
        invalid_ids=sorted(invalid), invalid_evidence_ids=sorted(bad_sources),
        unretrieved_evidence_ids=sorted(unobserved), cited_evidence_ids=sorted(cited),
        evidence_valid=evidence_shape and assertions_shape and not bad_sources and not unobserved,
    )
    if assertions_shape and score_relationships:
        edges = set(distinct)
        true_edges = {edge for edge in edges if relationship_truth.is_true(edge)}
        total = len(edges) + len(invalid_assertions)
        matched_requirements = {
            pattern for pattern in relevant if any(matches_qualifiers(pattern, edge) for edge in true_edges)
        }
        fulfilled = sum(any(alternative <= matched_requirements for alternative in group) for group in groups)
        result.update(
            required_relationship_recall=fulfilled / len(groups) if groups else 1.0,
            factual_relationship_precision=len(true_edges) / total if total else 1.0,
            false_relationship_rate=(total - len(true_edges)) / total if total else 0.0,
            irrelevant_assertion_count=sum(not any(matches_qualifiers(pattern, edge) for pattern in relevant)
                                           for edge in true_edges),
            invalid_assertion_count=len(invalid_assertions), distinct_assertion_count=total,
        )
        audited = {edge for edge in edges if edge in support}
        supported = {edge for edge in audited if any(
            route <= distinct[edge] and route <= retrieved for route in support[edge]
        )}
        result["audited_assertion_count"] = len(audited)
        result["evidence_supported_relationship_accuracy"] = len(supported) / len(audited) if audited else None
        result["unsupported_assertions"] = sorted(
            [{field: value for field, value in zip(EDGE_FIELDS, edge)} for edge in audited - supported],
            key=stable_json,
        )
        if total - len(true_edges):
            result["failure_tags"].append("false_relationship")
        if fulfilled < len(groups):
            result["failure_tags"].append("missing_required_relationship")
        if audited - supported:
            result["failure_tags"].append("unsupported_relationship_citation")
    result["exact_scope"] = bool(
        result["schema_valid"] and not invalid and prediction is not None and prediction == truth
    )
    result["strict_success"] = bool(
        result["exact_scope"] and result["numerical_correct"] and result["evidence_valid"]
    )
    if errors:
        result["failure_tags"].append("invalid_output")
    if invalid:
        result["failure_tags"].append("invalid_id")
    if prediction is not None and prediction != truth:
        result["failure_tags"].append("scope_mismatch")
    if not result["numerical_correct"]:
        result["failure_tags"].append("incorrect_total")
    if not result["evidence_valid"]:
        result["failure_tags"].append("invalid_evidence")
    if not result["evidence_complete"]:
        result["failure_tags"].append("incomplete_evidence_retrieval")
    if result["duplicate_ids"]:
        result["failure_tags"].append("duplicate_alias")
    return finish()
