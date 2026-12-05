"""Matched objective transitions and descriptive environment macro averages."""

from collections import defaultdict
from statistics import mean

from revenuescope.grading.scorer import ArtifactError


PAIR_SUFFIXES = (("t01", "t02"), ("t01", "t03"), ("t02", "t03"))
LABELS = {(False, False): "stay-out", (True, True): "stay-in",
          (False, True): "enter", (True, False): "exit"}
TASK_METRICS = (
    "exact_scope", "strict_success", "f1", "numerical_correct", "gross_scope_error_cents",
    "normalized_scope_error", "required_relationship_recall", "factual_relationship_precision",
    "evidence_complete", "evidence_valid",
)


def _group(row):
    return (row["batch_id"], row["model_id"], row["condition"], row["environment_id"], row["repeat_index"])


def transitions(scores, pairs=None):
    """Use both membership states, with changed records reported separately.

    Model-invalid pairs count as incorrect; missing/infrastructure pairs are null.
    Common universe = union of both declared eligible sets and both true sets.
    Stable irrelevant records never enter changed_accuracy.
    """
    grouped = defaultdict(dict)
    for score in scores:
        group = grouped[_group(score)]
        if score["task_id"] in group:
            raise ArtifactError("Duplicate task cell in analysis; select terminal attempts first")
        group[score["task_id"]] = score
    result = []
    for group_id, tasks in sorted(grouped.items()):
        batch, model, condition, environment, repeat = group_id
        task_pairs = pairs if pairs is not None else [
            (f"{environment}_{a}", f"{environment}_{b}") for a, b in PAIR_SUFFIXES
        ]
        for left_id, right_id in task_pairs:
            left, right = tasks.get(left_id), tasks.get(right_id)
            row = dict(batch_id=batch, model_id=model, condition=condition, environment_id=environment,
                       repeat_index=repeat, left_task_id=left_id, right_task_id=right_id,
                       pair_status="complete", paired_exact=None, paired_strict=None,
                       changed_accuracy=None, changed_correct=0, changed_count=0,
                       class_accuracy={label: None for label in LABELS.values()},
                       class_counts={label: 0 for label in LABELS.values()},
                       class_correct={label: 0 for label in LABELS.values()}, records=[])
            if left is None or right is None:
                row["pair_status"] = "partial"
                result.append(row)
                continue
            if any(s["operational_category"] == "infrastructure_missing" for s in (left, right)):
                row["pair_status"] = "infrastructure_missing"
                result.append(row)
                continue
            valid_states = all(s["included_canonical_ids"] is not None and s["schema_valid"]
                               and not s["invalid_ids"] for s in (left, right))
            if not valid_states:
                row["pair_status"] = "invalid_prediction"
            row["paired_exact"] = bool(left["exact_scope"] and right["exact_scope"])
            row["paired_strict"] = bool(left["strict_success"] and right["strict_success"])
            truth_left, truth_right = set(left["expected_canonical_ids"]), set(right["expected_canonical_ids"])
            universe = set(left["eligible_canonical_ids"]) | set(right["eligible_canonical_ids"]) | truth_left | truth_right
            predicted_left, predicted_right = set(left["included_canonical_ids"] or []), set(right["included_canonical_ids"] or [])
            for rid in sorted(universe):
                actual = (rid in truth_left, rid in truth_right)
                predicted = (rid in predicted_left, rid in predicted_right) if valid_states else None
                label = LABELS[actual]
                correct = predicted == actual
                row["class_counts"][label] += 1
                row["class_correct"][label] += int(correct)
                row["records"].append(dict(record_id=rid, truth_transition=label,
                                           predicted_transition=LABELS[predicted] if predicted is not None else None,
                                           correct=correct))
                if actual[0] != actual[1]:
                    row["changed_count"] += 1
                    row["changed_correct"] += int(correct)
            if row["changed_count"]:
                row["changed_accuracy"] = row["changed_correct"] / row["changed_count"]
            row["class_accuracy"] = {
                label: row["class_correct"][label] / count if count else None
                for label, count in row["class_counts"].items()
            }
            result.append(row)
    return result


def _summary(rows, metric):
    values = [float(row[metric]) for row in rows if row[metric] is not None]
    return {"mean": mean(values) if values else None, "n": len(values), "total": len(rows)}


def aggregate(scores, pairs=None):
    """Summarize tasks/pairs within environments, then weight environments equally.

    Batch IDs are kept separate. Missing rows cannot be inferred without a manifest;
    attempted/completed/failed/infrastructure counts below refer to observed rows.
    """
    pair_rows = transitions(scores, pairs)
    by_environment = defaultdict(list)
    for score in scores:
        by_environment[(score["batch_id"], score["model_id"], score["condition"], score["environment_id"])].append(score)
    environments = []
    for group, rows in sorted(by_environment.items()):
        batch, model, condition, environment = group
        observed_pairs = [pair for pair in pair_rows if (
            pair["batch_id"], pair["model_id"], pair["condition"], pair["environment_id"]
        ) == group]
        env = dict(batch_id=batch, model_id=model, condition=condition, environment_id=environment,
                   observed_rows=len(rows), model_attempts=sum(s["operational_category"] == "model_attempt" for s in rows),
                   infrastructure_missing=sum(s["operational_category"] == "infrastructure_missing" for s in rows),
                   completed=sum(s["status"] == "completed" for s in rows),
                   invalid_outputs=sum(s["status"] == "invalid_output" or
                                       (s["status"] == "completed" and s["schema_valid"] is False) for s in rows),
                   invalid_id_outputs=sum(bool(s["invalid_ids"]) for s in rows),
                   model_limit_failures=sum(s["status"] in {"timeout", "budget_exhausted"} for s in rows),
                   strict_failures=sum(s["strict_success"] is False for s in rows),
                   metrics={metric: _summary(rows, metric) for metric in TASK_METRICS},
                   pair_counts={status: sum(p["pair_status"] == status for p in observed_pairs)
                                for status in ("complete", "partial", "infrastructure_missing", "invalid_prediction")},
                   pair_metrics={metric: _summary(observed_pairs, metric)
                                 for metric in ("changed_accuracy", "paired_exact", "paired_strict")})
        # Report both n and success conditional on factual + required reported edges.
        discovered = [s for s in rows if s["required_relationship_recall"] == 1
                      and s["factual_relationship_precision"] == 1]
        env["scope_given_correct_reported_relationships"] = _summary(discovered, "exact_scope")
        environments.append(env)
    model_groups = defaultdict(list)
    for env in environments:
        model_groups[(env["batch_id"], env["model_id"], env["condition"])].append(env)
    macro = []
    for (batch, model, condition), envs in sorted(model_groups.items()):
        metrics = {}
        for family in ("metrics", "pair_metrics"):
            for metric in envs[0][family]:
                eligible = [env[family][metric]["mean"] for env in envs if env[family][metric]["mean"] is not None]
                metrics[metric] = dict(mean=mean(eligible) if eligible else None,
                                       environments=len(eligible),
                                       observations=sum(env[family][metric]["n"] for env in envs),
                                       total_observations=sum(env[family][metric]["total"] for env in envs))
        macro.append(dict(batch_id=batch, model_id=model, condition=condition,
                          environment_count=len(envs), metrics=metrics))
    return {"environments": environments, "macro": macro, "pairs": pair_rows,
            "limitations": ["Descriptive environment macro means; no independence or causal claim.",
                            "Missing unrecorded runs require a frozen external manifest; counts here are observed rows.",
                            "Conditions are separate; no pooled A/C causal estimate or silent complete-case matching."]}


def manifest_coverage(scores, manifest):
    """Explicit planned cells: never infer the sweep or repetition count from results."""
    batch = manifest["batch_id"]
    expected = set()
    for cell in manifest["planned_cells"]:
        identity = (batch, cell["model_id"], cell["condition"], cell["task_id"], cell["repeat_index"])
        if identity in expected:
            raise ArtifactError("Duplicate planned cell in analysis manifest")
        expected.add(identity)
    observed = {(s["batch_id"], s["model_id"], s["condition"], s["task_id"], s["repeat_index"]): s for s in scores}
    if len(observed) != len(scores) or not observed.keys() <= expected:
        raise ArtifactError("Duplicate or unplanned observed cell")
    def names(identity):
        _, model, condition, task, repeat = identity
        return dict(model_id=model, condition=condition, task_id=task, repeat_index=repeat)
    return dict(planned=len(expected), observed=len(observed),
                unrecorded=[names(cell) for cell in sorted(expected - observed.keys())],
                infrastructure_missing=sum(s["operational_category"] == "infrastructure_missing" for s in scores),
                model_attempts=sum(s["operational_category"] == "model_attempt" for s in scores))
