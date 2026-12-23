"""Invariant I4 (ADR-0007 A11): artifact verification rejects contradictory evidence and accepts legitimate terminal
provider responses, using the producer's own conventions.

The fixture runs the complete public stand-in grid through the authorized path with every legitimate failure mixed
in: a null B/C completion (an eligible model failure), a billed HTTP 500 and its re-attempt, an ambiguous malformed
tool call and its re-attempt, a multi-turn A run with one response lacking usage, and a spending interruption followed
by a resume. Official verification must accept that batch, and must refuse every contradictory receipt or edited
record laid over it."""

import json
import shutil

import pytest

from revenuescope.analysis.official import NotOfficial, official_report
from revenuescope.runner.execute import execute
from revenuescope.runner.matched import FINAL_STATES, cell_states, export_batch, load_plan, snapshot_destination
from revenuescope.runner.mock import ProviderHTTPError
from revenuescope.runner.spend import SpendLimitReached
from tests.analysis.test_official import AUTH, PLAN, STAND_IN, reseal, rewrite, rows
from tests.runner.test_matched import ANSWER
from tests.support import DEV, activate, approval, confirm_booked, dev_tasks, plan_file, registry

SEED = {**PLAN, "schedule_seed": 4242}


def scripted(state: dict):
    def reply(message, usage=True):
        out = {"id": f"g{state['n']}", "choices": [{"message": message, "finish_reason": "stop"}]}
        if usage:
            out["usage"] = {"prompt_tokens": 1000, "completion_tokens": 10}
        return out

    def transport(body):
        state["n"] += 1
        if state["n"] == state.get("interrupt_at"):
            raise SpendLimitReached("Spending guard: synthetic interruption")
        if not body.get("tools"):
            state["bc"] += 1
            if state["bc"] == 1:
                return reply({"role": "assistant", "content": None})            # a null completion
            if state["bc"] == 2:
                raise ProviderHTTPError(500)                                     # billed, infrastructure
            return reply({"role": "assistant", "content": json.dumps(ANSWER)})
        if not any(m["role"] == "tool" for m in body["messages"]):
            state["a"] += 1
            if state["a"] == 1:                                                  # ambiguous: no tool name
                return reply({"content": None, "tool_calls": [{"id": "x", "type": "function",
                                                               "function": {"name": None, "arguments": "{}"}}]})
            return reply({"role": "assistant", "content": None, "tool_calls": [
                {"id": "s", "type": "function", "function": {"name": "search_crm", "arguments": '{"query": "Corvane"}'}}]})
        state["submit"] += 1
        return reply({"role": "assistant", "content": None, "tool_calls": [
            {"id": "a", "type": "function", "function": {"name": "submit_answer",
                                                         "arguments": json.dumps({"answer": ANSWER})}}]},
                     usage=state["submit"] != 1)                                 # one A response without usage
    return transport


@pytest.fixture(scope="module")
def legit(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("legit")
    plan_path = plan_file(tmp / "plan.json", SEED)
    approvals = registry(tmp / "approvals.json", approval(plan_path, stage="evaluation", authorization=f"{AUTH}-i4"))
    state = {"n": 0, "bc": 0, "a": 0, "submit": 0, "interrupt_at": 12}
    store, plan = tmp / "store", load_plan({**SEED, "task_ids": dev_tasks()})
    activate(plan_path, approvals, **STAND_IN)
    summaries = []
    for _ in range(4):                       # interrupted pass, resume, then the single re-attempts
        summaries.append(execute(plan_path, DEV, batch_id="legit", store_root=store,
                                 transport_factory=lambda p: scripted(state), git_commit="0" * 40,
                                 approvals_path=approvals, reconcile=confirm_booked, **STAND_IN))
        if set(cell_states(store, plan, "legit").values()) <= set(FINAL_STATES):
            break
    export = snapshot_destination(tmp / "exports")
    export_batch(store, plan, "legit", export)
    return {"tmp": tmp, "plan": plan_path, "approvals": approvals, "export": export, "summaries": summaries}


def report(b, export=None):
    return official_report(export or b["export"], DEV, b["plan"], approvals_path=b["approvals"], **STAND_IN)


def copy(b, name):
    target = b["tmp"] / name
    shutil.copytree(b["export"], target)
    return target


def test_a_batch_full_of_legitimate_failures_is_verified(legit):
    """A10 audit P1.3 regression: a genuine null B/C completion and a genuine A run with partial usage were refused."""
    assert legit["summaries"][0]["interrupted"]["reason"] == "spending_guard"
    raw = rows(legit["export"] / "raw/raw.jsonl")
    transcripts = rows(legit["export"] / "raw/transcripts.jsonl")
    assert any(r["status"] == "invalid_output" and r["submission_raw"] == "" for r in raw)          # null completion
    assert any(r["status"] == "provider_error" for r in raw)                                         # infrastructure
    assert any(r["attempt_index"] == 1 for r in raw)                                                 # re-attempts
    partial = [t for t in transcripts if t["condition"] == "A" and t["turns"]
               and any(x["input_tokens"] is None for x in t["turns"]) and any(x["input_tokens"] for x in t["turns"])]
    assert partial                                                                                    # partial usage
    receipt = json.loads((legit["export"] / "raw/receipt.json").read_text())
    assert receipt["interruptions"] and receipt["batch_complete"]
    rep, _ = report(legit)
    assert rep["reconciliation"]["final"] and rep["ambiguous_tool_calls"]["ambiguous_first_attempts"] == 1


@pytest.mark.parametrize("field, change", [
    ("attempt_rows", lambda r: r["attempt_rows"] + 1),
    ("terminal_cells", lambda r: 0),
    ("statuses", lambda r: {"timeout": 155}),
    ("cell_states", lambda r: {"infrastructure_after_reattempt": r["planned_cells"]}),
    ("missing_cells", lambda r: ["synthetic"]),
    ("pending_cells", lambda r: ["synthetic"]),
    ("batch_complete", lambda r: False),
    ("planned_cells", lambda r: r["planned_cells"] + 1),
])
def test_every_contradictory_receipt_count_is_refused(legit, field, change):
    """A10 audit P1.3 regression: a receipt claiming zero terminal cells, 155 timeouts and only final infrastructure
    failures passed for a batch of model outcomes. Every count is now derived from the exported attempts."""
    export = copy(legit, f"receipt-{field}")
    receipt = json.loads((export / "raw/receipt.json").read_text())
    receipt[field] = change(receipt)
    (export / "raw/receipt.json").write_text(json.dumps(receipt))
    with pytest.raises(NotOfficial, match=f"{field}.*differ from the counts derived"):
        report(legit, export)


def test_the_a10_contradictory_receipt_is_refused(legit):
    export = copy(legit, "receipt-a10")
    receipt = json.loads((export / "raw/receipt.json").read_text())
    receipt.update(terminal_cells=0, statuses={"timeout": 155},
                   cell_states={"infrastructure_after_reattempt": receipt["planned_cells"]})
    (export / "raw/receipt.json").write_text(json.dumps(receipt))
    with pytest.raises(NotOfficial, match="differ from the counts derived"):
        report(legit, export)


def test_a_duplicate_key_in_a_verification_input_is_refused(legit):
    export = copy(legit, "receipt-duplicate")
    text = (export / "raw/receipt.json").read_text()
    (export / "raw/receipt.json").write_text(text.replace('"batch_complete": true',
                                                          '"batch_complete": false, "batch_complete": true', 1))
    with pytest.raises(ValueError, match="duplicate JSON key"):
        report(legit, export)


@pytest.mark.parametrize("name, where, change", [
    ("null-answer", lambda t: t["status"] == "invalid_output" and t["condition"] != "A",
     lambda t: {**t, "messages": t["messages"][:-1] + [{**t["messages"][-1], "content": "a different answer"}]}),
    ("partial-usage", lambda t: t["condition"] == "A" and any(x["input_tokens"] is None for x in t["turns"]),
     lambda t: {**t, "turns": [{**x, "input_tokens": 7} if x["input_tokens"] is None else x for x in t["turns"]]}),
])
def test_an_edited_legitimate_failure_record_is_still_refused(legit, name, where, change):
    export = copy(legit, f"edited-{name}")
    items = rows(export / "raw/transcripts.jsonl")
    index = next(i for i, t in enumerate(items) if where(t))
    items[index] = change(items[index])
    rewrite(export / "raw/transcripts.jsonl", items)
    reseal(export)
    with pytest.raises(NotOfficial):
        report(legit, export)
