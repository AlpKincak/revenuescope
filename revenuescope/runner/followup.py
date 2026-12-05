"""Apply the approved follow-up policy to recorded pilot attempts."""

from .schedule import ScheduledRun, logical_run_id


def scope_repeats(rows: list[dict], scores: list[dict]) -> list[ScheduledRun]:
    """Plan a second observation only for a valid completed wrong-scope cell."""
    scored = {(score["run_id"], score["attempt_index"]): score for score in scores}
    issued = {(row["task_id"], row["condition"], row["model_id"]) for row in rows if row["repeat_index"] == 1}
    repeats = {}
    for row in rows:
        key = row["task_id"], row["condition"], row["model_id"]
        if row["repeat_index"] != 0 or row["status"] != "completed" or key in issued:
            continue
        if row["usage"].get("finish_reason") != "stop":
            continue
        score = scored.get((row["run_id"], row["attempt_index"]))
        if score is None or score["schema_valid"] is not True or score["exact_scope"] is not False:
            continue
        task_id, condition, model_id = key
        repeats[key] = ScheduledRun(
            logical_run_id(row["batch_id"], task_id, model_id, condition, 1),
            task_id, model_id, condition, 1,
        )
    return sorted(repeats.values(), key=lambda run: run.run_id)


def manual_infrastructure_attempt(rows: list[dict]) -> int:
    """Permit at most one manually selected retry of a recorded provider error."""
    if len(rows) != 1 or rows[0]["attempt_index"] != 0 or rows[0]["status"] != "provider_error":
        raise ValueError("A manual rerun requires a single initial infrastructure error")
    return 1
