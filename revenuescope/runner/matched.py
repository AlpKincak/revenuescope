"""Comparable A/B/C batches (ADR-0006, D10/D12/D16/D17): plans, manifests, seeded schedules and execution.

A matched plan lists tasks, conditions, repetitions and one inference profile per model. Every cell (task, model,
condition, repetition) runs in a fresh session with a fresh client from ``client_factory``, in a seeded random order
that is reproducible from the plan and batch ID. Attempts are written immutably; a cell whose terminal attempt failed
for infrastructure reasons may be re-attempted once (D10), and the original attempt is kept.

Execution needs an explicit ``client_factory``. This module never creates a network client on its own: offline
verification uses scripted clients. Paid runs need separate approval (ADR-0006, D15).
"""

import argparse
import fcntl
import hashlib
import json
import threading
from contextlib import contextmanager
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from .agent_loop import LoopLimits, canonical, run_condition_a, sha256_text, single_turn_transcript
from .attempt_store import AttemptStore, write_immutable
from .conditions import PreparedCondition, build_condition_a, condition_a_template_hash, prompt_template_hash
from .inference import InferenceProfile
from .inputs import load_public_task, load_visible_records
from .mock_batch_cli import prepare_batch_inputs
from .records import run_condition_attempt
from .schedule import ScheduledRun, draft_manifest, schedule_runs
from .protocols import DatasetProtocol, load_protocol
from .lineage import transcript_bytes
from .package import BATCH_ENTRY, runner_identity
from .private import open_private, private_dir
from .spend import GuardedTransport, SpendDiscrepancy, SpendLedger, SpendLimitReached, state_dir
from .tool_client import TOOL_CALL_POLICY, ChatCompletionsClient, SingleTurnProvider
from .tools import ACCOUNTING_POLICY_ID

PLAN_SCHEMA = "revenuescope-matched-plan-1"
MODE = "matched-v1"
INFRASTRUCTURE = ("provider_error", "harness_error")
MAX_ATTEMPTS = 2  # the original attempt plus one infrastructure re-attempt
INTERRUPTIONS = "interruptions.jsonl"   # spending-guard interruptions (A8.9): auditable, never outcomes
SPEND_BINDING = "spend-binding.json"     # the one ledger a batch may spend from (A9)
FINAL_STATES = ("model_outcome", "infrastructure_after_reattempt")
CLAIMS = "claims"                        # an attempt is claimed before its first request (A10)
_LOCK_HOLDER = threading.local()         # re-entry by the thread that holds the execution lock (A11, I2)


class ExecutionBusy(RuntimeError):
    """Another execution process holds the exclusive execution lock (A10: one active execution at a time)."""


class UncertainState(RuntimeError):
    """An attempt or artifact state cannot be established; execution halts until an audited manual reconciliation
    (``python -m revenuescope.runner.recovery``) records what happened (A10)."""


@contextmanager
def exclusive_execution(*, simulated: bool = False, state: Path | None = None):
    """Hold the machine-wide execution lock (``<state>/execution.lock``) for one execution: a batch, a whole Stage 1
    run including its preflights (A11, I2), an export, or a recovery (A12). The holding thread may re-enter (Stage 1
    runs its batches inside its own hold); any other thread or process gets ``ExecutionBusy``. ``state`` names the
    state directory explicitly (recovery derives it from the ledger's location)."""
    if getattr(_LOCK_HOLDER, "depth", 0):
        _LOCK_HOLDER.depth += 1
        try:
            yield
        finally:
            _LOCK_HOLDER.depth -= 1
        return
    path = Path(state or state_dir(simulated=simulated)) / "execution.lock"
    with open_private(path, "a+") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ExecutionBusy("Another execution is active (exclusive execution lock held); refusing to start") from None
        _LOCK_HOLDER.depth = 1
        try:
            yield
        finally:
            _LOCK_HOLDER.depth = 0
            fcntl.flock(handle, fcntl.LOCK_UN)
PURPOSES = ("verification", "calibration", "evaluation")


@dataclass(frozen=True)
class MatchedPlan:
    split: str
    task_ids: tuple[str, ...]
    conditions: tuple[str, ...]
    repetitions: int
    schedule_seed: int
    profiles: tuple[InferenceProfile, ...]
    purpose: str
    protocol: DatasetProtocol = load_protocol("v0.1.1")

    @property
    def model_ids(self) -> list[str]:
        return [p.model_id for p in self.profiles]

    def profile(self, model_id: str) -> InferenceProfile:
        return next(p for p in self.profiles if p.model_id == model_id)

    def as_schedule_plan(self) -> dict:
        return {"split": self.split, "task_ids": list(self.task_ids), "model_ids": self.model_ids,
                "conditions": list(self.conditions), "limits": dict(self.protocol.limits)}


LIMITS = load_protocol("v0.1.1").limits   # v0.1.1 limits (ADR-0006); a plan's own limits come from its protocol


def load_plan(source: Path | dict) -> MatchedPlan:
    data = json.loads(Path(source).read_text(encoding="utf-8")) if not isinstance(source, dict) else source
    expected = {"schema", "split", "task_ids", "conditions", "repetitions", "schedule_seed", "profiles",
                "condition_a", "prompt", "purpose"}
    if set(data) - {"dataset"} != expected or data["schema"] != PLAN_SCHEMA:
        raise ValueError(f"A matched plan needs exactly the fields {sorted(expected)} (plus an optional dataset) and "
                         f"schema {PLAN_SCHEMA}")
    protocol = load_protocol(data.get("dataset", "v0.1.1"))
    split = data["split"]
    if split not in ("dev", "pilot", "heldout"):
        raise ValueError("split must be dev, pilot or heldout")
    tasks = data["task_ids"]
    if not tasks or len(set(tasks)) != len(tasks) or any(not str(t).startswith(f"{split}_") for t in tasks):
        raise ValueError("task_ids must be unique tasks of the plan's split")
    conditions = data["conditions"]
    if not conditions or len(set(conditions)) != len(conditions) or set(conditions) - {"A", "B", "C"}:
        raise ValueError("conditions must be a non-empty subset of A, B, C")
    if type(data["repetitions"]) is not int or data["repetitions"] < 1 or type(data["schedule_seed"]) is not int:
        raise ValueError("repetitions must be a positive integer and schedule_seed an integer")
    if data["condition_a"] != {"search_policy": protocol.policy.policy_id, "max_retrieval_calls": protocol.max_retrieval_calls,
                               "max_submissions": protocol.max_submissions}:
        raise ValueError(f"The {protocol.dataset} protocol fixes Condition A at {protocol.policy.policy_id}, "
                         f"{protocol.max_retrieval_calls} retrieval calls and {protocol.max_submissions} submission attempts")
    if data["prompt"] != {"submission_policy": "adr-0005", "prompt_v2": True}:
        raise ValueError("Matched runs use the ADR-0005 envelope and the prompt-v2 response block")
    if data["purpose"] not in PURPOSES:
        raise ValueError(f"purpose must be one of {PURPOSES}")
    profiles = tuple(InferenceProfile.from_dict(p) for p in data["profiles"])
    if not profiles or len({p.model_id for p in profiles}) != len(profiles) or len({p.profile_id for p in profiles}) != len(profiles):
        raise ValueError("Each model needs exactly one inference profile")
    for profile in profiles:
        check_token_budgets(profile, protocol, conditions)
    return MatchedPlan(split, tuple(tasks), tuple(conditions), data["repetitions"], data["schedule_seed"], profiles,
                       data["purpose"], protocol)


def largest_request(budgets: dict, conditions, tokenizer: str | None) -> int:
    """The largest request input of a dataset version under a model's tokenizer (measured, or bounded when unknown)."""
    measured = budgets["max_request_tokens"]
    if tokenizer in measured:
        return max(measured[tokenizer][c] for c in conditions)
    return -(-max(measured[t][c] for t in measured for c in conditions) * budgets["unknown_tokenizer_margin_pct"] // 100)


def check_token_budgets(profile: InferenceProfile, protocol: DatasetProtocol, conditions) -> None:
    """ADR-0007, A3: a v0.2 profile must declare its context window, and its limits must let every cell use its full
    allowance: the largest request fits the window with the output limit, the cumulative input cap is at least the
    protocol's floor, the older input-plus-output cap and the wall-clock limit cannot bind first."""
    budgets = protocol.token_budgets
    if budgets is None:
        return
    name = profile.profile_id
    if profile.context_window_tokens is None or profile.cumulative_input_token_cap is None:
        raise ValueError(f"{name}: {protocol.dataset} profiles must set context_window_tokens and "
                         "cumulative_input_token_cap")
    if profile.max_output_tokens < budgets["min_max_output_tokens"]:
        raise ValueError(f"{name}: max_output_tokens is below the {protocol.dataset} floor of "
                         f"{budgets['min_max_output_tokens']}")
    largest = largest_request(budgets, conditions, profile.prompt_tokenizer)
    needed = largest + budgets["request_allowance_tokens"] + profile.max_output_tokens
    if profile.context_window_tokens < needed:
        basis = (f"measured with {profile.prompt_tokenizer}" if profile.prompt_tokenizer in budgets["max_request_tokens"]
                 else "bounded for an unmeasured tokenizer")
        raise ValueError(f"{name}: a context window of {profile.context_window_tokens} tokens cannot hold the largest "
                         f"{protocol.dataset} request ({largest} tokens, {basis}) plus "
                         f"{budgets['request_allowance_tokens']} allowance and {profile.max_output_tokens} output tokens")
    if "A" in conditions:
        turns = protocol.limits["max_turns"]
        if profile.run_timeout_seconds < turns * profile.request_timeout_seconds:
            raise ValueError(f"{name}: run_timeout_seconds must be at least max_turns x request_timeout_seconds "
                             f"({turns * profile.request_timeout_seconds}) so that the wall clock cannot end a run "
                             "before its turns are used")
        if profile.cumulative_input_token_cap < budgets["min_cumulative_input_tokens"]:
            raise ValueError(f"{name}: cumulative_input_token_cap is below the {protocol.dataset} floor of "
                             f"{budgets['min_cumulative_input_tokens']}")
        ceiling = profile.cumulative_input_token_cap + protocol.limits["max_turns"] * profile.max_output_tokens
        if profile.cumulative_token_cap < ceiling:
            raise ValueError(f"{name}: cumulative_token_cap must be at least the input cap plus max_turns x "
                             f"max_output_tokens ({ceiling}) so that it never binds first")


def _environment(root: Path, split: str, task_id: str) -> Path:
    world = task_id.rsplit("_t", 1)[0]
    return root / "fixtures" / "atlas" if world == "dev_atlas_001" else root / "data" / split / world


def prepare_inputs(plan: MatchedPlan, root: Path) -> dict:
    """Model-visible inputs per (task, condition): the prepared prompt and, for A, the world's visible records."""
    prepared: dict = {}
    bc = [c for c in plan.conditions if c in ("B", "C")]
    if bc:
        views = prepare_batch_inputs({"split": plan.split, "task_ids": list(plan.task_ids), "conditions": bc}, root,
                                     policy="adr-0005", prompt_v2=True, record_format=plan.protocol.record_format)
        prepared.update({key: (item, None) for key, item in views.items()})
    if "A" in plan.conditions:
        card = plan.protocol.environment_card()
        for task_id in plan.task_ids:
            env = _environment(root, plan.split, task_id)
            task = load_public_task(env, task_id)
            prompt = build_condition_a(task, policy="adr-0005", prompt_v2=True, environment_card=card)
            prepared[task_id, "A"] = (prompt, load_visible_records(env))
    return prepared


def protocol(plan: MatchedPlan, prepared: dict) -> dict:
    card = plan.protocol.environment_card()
    return {
        "mode": MODE,
        "dataset": plan.protocol.dataset,
        "dataset_protocol": {**plan.protocol.config(), "sha256": plan.protocol.sha256},
        "purpose": plan.purpose,
        "excluded_from_results": plan.purpose != "evaluation",
        "accounting_policy": ACCOUNTING_POLICY_ID,
        "tool_call_policy": TOOL_CALL_POLICY,
        "runner_source_sha256": runner_identity(),
        "batch_runner_sha256": runner_identity(BATCH_ENTRY),
        "limits": dict(plan.protocol.limits),
        "search_policy": {**plan.protocol.policy.config(), "sha256": plan.protocol.policy.sha256},
        "tool_specs_sha256": plan.protocol.tool_specs_sha256(),
        "environment_card_sha256": sha256_text(card),
        "submission_policy": "adr-0005",
        "prompt_version": "v2",
        "prompt_template_sha256": {
            "A": condition_a_template_hash(environment_card=card),
            "B": prompt_template_hash("B", policy="adr-0005", prompt_v2=True, record_format=plan.protocol.record_format),
            "C": prompt_template_hash("C", policy="adr-0005", prompt_v2=True, record_format=plan.protocol.record_format),
        },
        "rendered_prompt_sha256": {f"{t}/{c}": sha256_text(item.prompt) for (t, c), (item, _) in sorted(prepared.items())},
        "profiles": {p.model_id: {**p.to_dict(), "sha256": p.sha256} for p in plan.profiles},
        "repetitions": plan.repetitions,
    }


def matched_manifest(plan: MatchedPlan, prepared: dict, *, batch_id: str, root: Path, git_commit: str,
                     created_at: str) -> dict:
    index = root / "data" / "manifest.json" if plan.protocol.dataset == "v0.1.1" else root / "index.json"
    dataset = json.loads(index.read_text(encoding="utf-8"))
    proto = protocol(plan, prepared)
    manifest = draft_manifest(
        {**plan.as_schedule_plan(), "protocol": proto}, batch_id=batch_id, git_commit=git_commit,
        dataset_version=dataset["dataset_version"], dataset_hash=dataset["dataset_hash"],
        seed=plan.schedule_seed, max_provider_retries=0, created_at=created_at, repetitions=plan.repetitions,
    )
    manifest.update(proto)
    manifest["schedule"] = [run.run_id for run in schedule(plan, batch_id)]
    return manifest


def schedule(plan: MatchedPlan, batch_id: str) -> list[ScheduledRun]:
    return schedule_runs(plan.as_schedule_plan(), batch_id=batch_id, seed=plan.schedule_seed,
                         repetitions=plan.repetitions)


def _transcript_path(store_root: Path, run_id: str, attempt: int) -> Path:
    return store_root / "transcripts" / hashlib.sha256(run_id.encode("utf-8")).hexdigest() / f"{attempt}.json"


def is_paid(profile: InferenceProfile) -> bool:
    """A profile that can incur charges: any non-simulated endpoint, or any profile with prices (A9)."""
    return not profile.simulated or profile.pricing is not None


def bind_ledger(store_root: Path, ledger: SpendLedger | None, binding: dict | None = None) -> dict:
    """Bind the batch to one spending ledger and, for paid batches, one approved plan and stage, before anything is
    sent; a resume must present the same ledger and approval (A9, A10)."""
    record = {"ledger_id": None if ledger is None else ledger.ledger_id,
              "authorization": None if ledger is None else ledger.authorization,
              "ledger_path": None if ledger is None else str(Path(ledger.path).resolve()), **(binding or {})}
    path = store_root / SPEND_BINDING
    if path.exists():
        stored = json.loads(path.read_text(encoding="utf-8"))
        if stored["ledger_id"] != record["ledger_id"]:
            raise ValueError(f"This batch is bound to spending ledger {stored['ledger_id']}; a fresh or different "
                             "ledger cannot continue it (raise the bound ledger's limit with an audited event instead)")
        if {k: stored.get(k) for k in record} != record:
            raise ValueError("This batch is bound to another approved plan, stage or authorization")
        return stored
    write_immutable(path, (json.dumps(record, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return record


def _claims_dir(store_root: Path, run_id: str) -> Path:
    return store_root / CLAIMS / hashlib.sha256(run_id.encode("utf-8")).hexdigest()


def open_claims(store_root: Path, run_id: str, attempt: int) -> list[int]:
    """Claims on ``attempt`` that were neither completed (a raw row) nor closed (interruption or resolution)."""
    directory = _claims_dir(store_root, run_id)
    claimed = {int(p.name.split(".")[1]) for p in directory.glob(f"{attempt}.*.claim.json")}
    closed = {int(p.name.split(".")[1]) for p in directory.glob(f"{attempt}.*.closed.json")}
    return sorted(claimed - closed)


def _claim(store_root: Path, run_id: str, attempt: int) -> int:
    directory = _claims_dir(store_root, run_id)
    n = len(list(directory.glob(f"{attempt}.*.claim.json")))
    write_immutable(directory / f"{attempt}.{n}.claim.json", (json.dumps(
        {"run_id": run_id, "attempt_index": attempt, "claim": n, "at": datetime.now(timezone.utc).isoformat()},
        sort_keys=True) + "\n").encode("utf-8"))
    return n


def close_claim(store_root: Path, run_id: str, attempt: int, n: int, reason: str, **detail) -> None:
    write_immutable(_claims_dir(store_root, run_id) / f"{attempt}.{n}.closed.json", (json.dumps(
        {"run_id": run_id, "attempt_index": attempt, "claim": n, "reason": reason,
         "at": datetime.now(timezone.utc).isoformat(), **detail}, sort_keys=True) + "\n").encode("utf-8"))


def row_bytes(row: dict) -> bytes:
    return (json.dumps(row, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def check_store(store_root: Path, plan: MatchedPlan, batch_id: str, ledger: SpendLedger | None) -> None:
    """Halt on any state that cannot be established (A10): a claimed attempt with no committed row and no recorded
    interruption or resolution; a row without its transcript; and, for paid batches, a committed attempt without its
    producer record in the ledger (or with different hashes)."""
    store = AttemptStore(store_root / "attempts")
    produced = {(e["run_id"], e["attempt_index"]): e for e in ledger.attempts(batch_id)} if ledger is not None else None
    problems = []
    for run in schedule(plan, batch_id):
        rows = store.attempts(run.run_id)
        for row in rows:
            path = _transcript_path(store_root, run.run_id, row["attempt_index"])
            if not path.is_file():
                problems.append(f"{run.run_id} attempt {row['attempt_index']}: raw row without its transcript")
                continue
            if produced is not None:
                event = produced.get((run.run_id, row["attempt_index"]))
                if event is None or event["raw_sha256"] != hashlib.sha256(row_bytes(row)).hexdigest() or \
                        event["transcript_sha256"] != hashlib.sha256(path.read_bytes()).hexdigest():
                    problems.append(f"{run.run_id} attempt {row['attempt_index']}: no matching producer record")
        if open_claims(store_root, run.run_id, len(rows)):
            problems.append(f"{run.run_id} attempt {len(rows)}: claimed, but neither committed nor interrupted")
    if problems:
        raise UncertainState("Execution halted; manual reconciliation required: " + "; ".join(problems[:10]))


def prepare_batch(plan: MatchedPlan, root: Path, *, batch_id: str, store_root: Path, git_commit: str,
                  ledger: SpendLedger | None, created_at: str | None = None, binding: dict | None = None) -> dict:
    """Persist the authoritative schedule (manifest) and the spending binding before any request, including a Stage 1
    preflight (A10). Returns the inputs prepared for execution."""
    prepared = prepare_inputs(plan, root)
    manifest = matched_manifest(plan, prepared, batch_id=batch_id, root=root, git_commit=git_commit,
                                created_at=created_at or datetime.now(timezone.utc).isoformat())
    manifest_path = store_root / "manifest.json"
    if manifest_path.exists():
        stored = json.loads(manifest_path.read_text(encoding="utf-8"))
        if {k: v for k, v in stored.items() if k != "created_at"} != {k: v for k, v in manifest.items() if k != "created_at"}:
            raise ValueError("The stored manifest belongs to a different plan or runner; refusing to mix batches")
    else:
        write_immutable(manifest_path, (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    bind_ledger(store_root, ledger, binding)
    return prepared


def run_matched_batch(plan: MatchedPlan, root: Path, *, batch_id: str, store_root: Path, git_commit: str,
                      client_factory=None, transport_factory=None, created_at: str | None = None,
                      clock=perf_counter) -> dict:
    """Execute (or resume) an **unpaid, simulated** verification batch (tests and offline checks).

    A10: paid execution has one authoritative path, ``revenuescope.runner.execute.execute``, which authorizes the
    approved plan bytes and binds the approved ledger. This function refuses any paid profile and any calibration or
    evaluation plan."""
    if any(is_paid(p) for p in plan.profiles):
        raise ValueError("A batch with a paid profile runs only through revenuescope.runner.execute (ADR-0007 A10)")
    if plan.purpose != "verification":
        raise ValueError("Calibration and evaluation batches run only through revenuescope.runner.execute")
    if (client_factory is None) == (transport_factory is None):
        raise ValueError("Pass exactly one of client_factory or transport_factory")
    return _run_batch(plan, root, batch_id=batch_id, store_root=store_root, git_commit=git_commit, ledger=None,
                      client_factory=client_factory, transport_factory=transport_factory, created_at=created_at,
                      clock=clock)


def _run_batch(plan: MatchedPlan, root: Path, *, batch_id: str, store_root: Path, git_commit: str,
               ledger: SpendLedger | None, client_factory=None, transport_factory=None, created_at: str | None = None,
               clock=perf_counter, binding: dict | None = None, authorization=None) -> dict:
    """The one execution loop (A10). Callers: ``run_matched_batch`` (unpaid) and ``execute.execute`` (paid, after
    authorization). A paid profile or a calibration or evaluation plan runs only with an ``Authorization`` issued by
    ``authority.authorize`` for this exact plan object. Under the exclusive lock the loop persists the schedule,
    halts on uncertain states, claims each attempt before its first request, writes the transcript before the raw row
    (the row is the commit marker), and records the producer evidence in the ledger."""
    paid = any(is_paid(p) for p in plan.profiles)
    if paid or plan.purpose != "verification":
        if authorization is None or not authorization.valid_for(plan) or \
                (paid and (ledger is None or client_factory is not None
                           or ledger.authorization != authorization.reference
                           or Path(ledger.path).resolve() != authorization.ledger_path.resolve())):
            raise ValueError("Paid, calibration and evaluation batches run only through revenuescope.runner.execute, "
                             "with an authorization issued for the approved plan and, when paid, its own ledger")
    with exclusive_execution(simulated=all(p.simulated for p in plan.profiles)):
        prepared = prepare_batch(plan, root, batch_id=batch_id, store_root=store_root, git_commit=git_commit,
                                 ledger=ledger, created_at=created_at, binding=binding)
        check_store(store_root, plan, batch_id, ledger)

        def client_for(profile: InferenceProfile, run: ScheduledRun, attempt: int):
            if client_factory is not None:
                return client_factory(profile)
            transport = transport_factory(profile)
            if ledger is not None:
                transport = GuardedTransport(transport, ledger, profile, context={
                    "batch_id": batch_id, "run_id": run.run_id, "attempt_index": attempt})
            return ChatCompletionsClient(profile, transport=transport)

        store = AttemptStore(store_root / "attempts")
        executed = 0
        for run in schedule(plan, batch_id):
            attempts = store.attempts(run.run_id)
            if attempts and (attempts[-1]["status"] not in INFRASTRUCTURE or len(attempts) >= MAX_ATTEMPTS):
                continue
            attempt = len(attempts)
            profile = plan.profile(run.model_id)
            claim = _claim(store_root, run.run_id, attempt)              # before the first request (A10)
            client = client_for(profile, run, attempt)
            item, records = prepared[run.task_id, run.condition]
            try:
                if run.condition == "A":
                    row, transcript = run_condition_a(
                        item, records, client, batch_id=batch_id, model_id=run.model_id, profile=profile,
                        limits=LoopLimits.for_profile(profile, max_retrieval_calls=plan.protocol.max_retrieval_calls),
                        repeat_index=run.repeat_index, attempt_index=attempt, protocol=plan.protocol,
                        clock=clock,
                    )
                else:
                    provider = SingleTurnProvider(client)
                    row = run_condition_attempt(provider, item, batch_id=batch_id, model_id=run.model_id,
                                                attempt_index=attempt, repeat_index=run.repeat_index)
                    transcript = single_turn_transcript(row, provider, profile, item)
            except SpendLimitReached as exc:
                # A8.9/A9: an administrative interruption leaves the batch incomplete. Completed outcomes stay; this
                # cell gets no row and stays outstanding with the same attempt index; the batch stops. Spend already
                # incurred for the discarded work stays in the ledger and is recorded here.
                interruption = {
                    "run_id": run.run_id, "attempt_index": attempt, "at": datetime.now(timezone.utc).isoformat(),
                    "reason": "spending_discrepancy" if isinstance(exc, SpendDiscrepancy) else "spending_guard",
                    "message": str(exc)[:300],
                    "ledger_id": None if ledger is None else ledger.ledger_id,
                    "spend_before_interruption_usd": None if ledger is None else round(
                        ledger.spent_by(batch_id=batch_id, run_id=run.run_id, attempt_index=attempt), 8),
                }
                with open_private(store_root / INTERRUPTIONS, "a") as fh:
                    fh.write(json.dumps(interruption, sort_keys=True) + "\n")
                close_claim(store_root, run.run_id, attempt, claim, "interrupted", reason_code=interruption["reason"])
                return {"batch_id": batch_id, "executed_attempts": executed, "interrupted": interruption,
                        **export_summary(store_root, plan, batch_id)}
            transcript_path = write_immutable(_transcript_path(store_root, run.run_id, attempt),
                                              transcript_bytes(transcript))
            store.write(row)                                           # the commit marker: after the transcript
            if ledger is not None:
                ledger.record_attempt(batch_id=batch_id, run_id=run.run_id, attempt_index=attempt,
                                      status=row["status"], raw_sha256=hashlib.sha256(row_bytes(row)).hexdigest(),
                                      transcript_sha256=hashlib.sha256(transcript_path.read_bytes()).hexdigest())
            executed += 1
        return {"batch_id": batch_id, "executed_attempts": executed, "interrupted": None,
                **export_summary(store_root, plan, batch_id)}


def _interruptions(store_root: Path) -> list[dict]:
    log = store_root / INTERRUPTIONS
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()] \
        if log.is_file() else []


def cell_state(attempts: list[dict], *, claimed: bool = False, interrupted: bool = False) -> str:
    """One scheduled cell's state, in the vocabulary reconciliation uses (A9):

    ``model_outcome`` and ``infrastructure_after_reattempt`` are final; ``uncertain_claimed`` (halts execution and
    export until reconciled), ``interrupted_pending`` (a spending interruption left the next attempt outstanding),
    ``infrastructure_pending_reattempt`` (an infrastructure attempt 0 whose single re-attempt has not run) and
    ``not_started`` are pending."""
    if attempts and attempts[-1]["status"] not in INFRASTRUCTURE:
        return "model_outcome"
    if len(attempts) >= MAX_ATTEMPTS:
        return "infrastructure_after_reattempt"
    if claimed:
        return "uncertain_claimed"
    if interrupted:
        return "interrupted_pending"
    return "infrastructure_pending_reattempt" if attempts else "not_started"


def receipt_counts(run_ids: list[str], attempts: dict[str, list[dict]], interruptions: list[dict],
                   claimed: frozenset = frozenset()) -> dict:
    """The derived fields of an export receipt, from the attempts alone (A11, I4). The exporter writes exactly these,
    and official verification recomputes them from the exported rows and the regenerated schedule; every field must
    be equal, so a receipt cannot claim counts or states its attempts do not show."""
    outstanding = {(i.get("run_id"), i.get("attempt_index")) for i in interruptions if isinstance(i, dict)}
    states = {r: cell_state(attempts.get(r, []), claimed=r in claimed,
                            interrupted=(r, len(attempts.get(r, []))) in outstanding) for r in run_ids}
    terminal = [attempts[r][-1] for r in run_ids if attempts.get(r)]
    pending = sorted(r for r, state in states.items() if state not in FINAL_STATES)
    return {"planned_cells": len(run_ids), "attempt_rows": sum(len(attempts.get(r, [])) for r in run_ids),
            "terminal_cells": len(terminal), "statuses": dict(sorted(Counter(t["status"] for t in terminal).items())),
            "missing_cells": sorted(r for r in run_ids if not attempts.get(r)), "pending_cells": pending,
            "batch_complete": not pending, "cell_states": dict(sorted(Counter(states.values()).items()))}


def _store_attempts(store_root: Path, plan: MatchedPlan, batch_id: str) -> tuple[list[str], dict, frozenset]:
    store = AttemptStore(store_root / "attempts")
    runs = schedule(plan, batch_id)
    attempts = {run.run_id: store.attempts(run.run_id) for run in runs}
    claimed = frozenset(r for r, a in attempts.items() if open_claims(store_root, r, len(a)))
    return [run.run_id for run in runs], attempts, claimed


def cell_states(store_root: Path, plan: MatchedPlan, batch_id: str) -> dict[str, str]:
    """One state per scheduled cell (``cell_state``)."""
    run_ids, attempts, claimed = _store_attempts(store_root, plan, batch_id)
    outstanding = {(i["run_id"], i["attempt_index"]) for i in _interruptions(store_root)}
    return {r: cell_state(attempts[r], claimed=r in claimed, interrupted=(r, len(attempts[r])) in outstanding)
            for r in run_ids}


def snapshot_destination(base: Path) -> Path:
    """A new, never-used export directory under ``base`` (``snapshot-001``, ``snapshot-002``, ...). Exports are
    immutable, so a resumed batch exports to a new snapshot instead of colliding with an earlier one (A9)."""
    private_dir(base)
    taken = sorted(int(p.name.split("-")[1]) for p in base.glob("snapshot-[0-9][0-9][0-9]") if p.is_dir())
    return base / f"snapshot-{(taken[-1] if taken else 0) + 1:03d}"


def export_summary(store_root: Path, plan: MatchedPlan, batch_id: str) -> dict:
    run_ids, attempts, claimed = _store_attempts(store_root, plan, batch_id)
    counts = receipt_counts(run_ids, attempts, _interruptions(store_root), claimed)
    return {k: counts[k] for k in ("planned_cells", "terminal_cells", "statuses")}


def export_batch(store_root: Path, plan: MatchedPlan, batch_id: str, destination: Path) -> dict:
    """Write raw/raw.jsonl (every attempt), raw/manifest.json, raw/transcripts.jsonl, raw/spend-binding.json and a
    receipt with their hashes. Refuses (A10) while any attempt or artifact state is uncertain, and (A11) while another
    thread or process holds the execution lock."""
    with exclusive_execution(simulated=all(p.simulated for p in plan.profiles)):
        return _export_batch(store_root, plan, batch_id, destination)


def _export_batch(store_root: Path, plan: MatchedPlan, batch_id: str, destination: Path) -> dict:
    binding = json.loads((store_root / SPEND_BINDING).read_text(encoding="utf-8"))
    if binding.get("ledger_path") and not Path(binding["ledger_path"]).is_file():
        raise UncertainState(f"The batch's bound ledger {binding['ledger_id']} is missing; restore it before export")
    ledger = SpendLedger.open_existing(Path(binding["ledger_path"])) if binding.get("ledger_path") else None
    if ledger is not None and ledger.ledger_id != binding["ledger_id"]:          # A12: a replaced journal
        raise UncertainState(f"The batch is bound to ledger {binding['ledger_id']}, but its journal now holds ledger "
                             f"{ledger.ledger_id}; manual reconciliation required")
    check_store(store_root, plan, batch_id, ledger)
    store = AttemptStore(store_root / "attempts")
    rows, transcripts = [], []
    for run in sorted(schedule(plan, batch_id), key=lambda r: r.run_id):
        for row in store.attempts(run.run_id):
            rows.append((json.dumps(row, sort_keys=True, allow_nan=False) + "\n").encode("utf-8"))
            transcripts.append(_transcript_path(store_root, run.run_id, row["attempt_index"]).read_bytes())
    raw = destination / "raw"
    write_immutable(raw / "raw.jsonl", b"".join(rows))
    write_immutable(raw / "transcripts.jsonl", b"".join(transcripts))
    write_immutable(raw / "manifest.json", (store_root / "manifest.json").read_bytes())
    write_immutable(raw / SPEND_BINDING, (store_root / SPEND_BINDING).read_bytes())
    run_ids, attempts, claimed = _store_attempts(store_root, plan, batch_id)
    interruptions = _interruptions(store_root)
    receipt = {
        "batch_id": batch_id, "mode": MODE, "interruptions": interruptions,
        "sha256": {name: hashlib.sha256((raw / name).read_bytes()).hexdigest()
                   for name in ("raw.jsonl", "transcripts.jsonl", "manifest.json", SPEND_BINDING)},
        **receipt_counts(run_ids, attempts, interruptions, claimed),
    }
    write_immutable(raw / "receipt.json", (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview a matched A/B/C batch (no model calls).")
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--dry-run", action="store_true", required=True)
    args = parser.parse_args()
    plan = load_plan(args.plan)
    prepared = prepare_inputs(plan, args.dataset_root)
    proto = protocol(plan, prepared)
    runs = schedule(plan, args.batch_id)
    print(json.dumps({
        "mode": "dry-run", "batch_id": args.batch_id, "purpose": plan.purpose, "cells": len(runs),
        "by_condition": dict(Counter(r.condition for r in runs)), "first_runs": [r.run_id for r in runs[:5]],
        "limits": proto["limits"], "search_policy_sha256": proto["search_policy"]["sha256"],
        "tool_specs_sha256": proto["tool_specs_sha256"], "prompt_template_sha256": proto["prompt_template_sha256"],
        "profiles": {m: p["sha256"] for m, p in proto["profiles"].items()},
        "note": "No model was called. Execution requires an explicit client factory and separate approval.",
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
