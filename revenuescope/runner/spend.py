"""Pre-call spending guard (Phase 4, ADR-0007 A7): no request is sent unless its worst-case cost fits the budget.

Gateway budgets are soft caps (the request that crosses a limit still completes), so paid runs also pass every request
through a local ledger:

* **Before sending**, the request's worst-case cost is reserved: an upper bound on its input tokens priced at the
  highest input rate the provider can charge (uncached input or a cache write), plus the full output limit priced at
  the output rate (reasoning is billed as output and counted in the output limit), plus any fixed per-request fee.
  The request is refused with ``SpendLimitReached`` if that reservation, added to everything already committed and
  every reservation still open (concurrent requests, other processes), would exceed the run's limit or the model's
  share of it.
* **After a response**, the reservation is settled at the larger of the cost computed from the reported usage at the
  profile's prices and any cost the gateway reports. Missing usage settles at the full reservation.
* **After a failure**, a request the gateway rejected with an HTTP status that is never billed (400, 401, 402, 403,
  404, 409, 413, 422, 429) is settled at zero. A timeout, a connection failure or any other error may still have been
  billed upstream, so it settles at the full reservation. Every re-attempt is a new request with its own reservation.
* A reservation that is never settled (a crash) stays counted at its full amount.

ADR-0007 A9 (remediation after the independent A8 review):

* **Reported charges always count.** A response settles at the largest of the computed cost, the reported charge and
  zero; missing usage with a reported charge settles at that charge, and missing both settles at the reservation.
* **Fail closed on discrepancies.** If a settled charge exceeds its worst-case reservation, or a reported charge
  exceeds the cost computed from usage at the profile's prices by more than 5%, the charge and the halt are written
  as **one** ``settle`` event (A10: atomic; no reservation can slip between them, and a crash cannot keep the charge
  without the halt). ``SpendDiscrepancy`` interrupts the batch. Every later reservation is refused until an audited
  ``resolve`` event records who reviewed it. Charges learned later from the provider's billing records are booked by
  ``reconcile_charges`` as ``adjust`` events, which halt the same way when they exceed what was settled.
* **Producer evidence (A10).** When an attempt's artifacts are committed, an ``attempt`` event records the hashes of
  its raw row and transcript. Official verification requires every snapshot attempt to match one of these events.
* **One durable history.** The ledger has a stable ``ledger_id`` and an optional spending ``authorization`` reference.
  It can only be reopened with its current limits; a higher approved limit is an audited ``raise`` event that keeps
  every settled charge and open reservation. Batch runners bind a batch to one ledger ID (``matched.py``).
* **Association.** Every reservation and settlement carries the batch, run, attempt and turn it belongs to, so work
  that a later interruption discards stays attributable.

ADR-0007 A11 (invariants I1 and I3):

* **One ledger per spending authorization.** A paid batch never receives a ledger from its caller. ``authority``
  opens the authorization's one ledger at a canonical path derived from the authorization reference
  (``ledger_path``), with the approved overall limit and a limit for **every** model of the approved plan
  (``SpendLedger.for_approval``). A changed approval is recorded as an audited ``amend`` event; every charge stays. A
  ledger with model limits refuses any reservation for a model without one.
* **Booking is not escalation.** ``reconcile_charges`` books every known provider charge above what was settled, however
  small; only a difference above the tolerance also halts. A response the provider reports but the ledger never settled
  is returned as unmatched, never ignored.

This bounds spending by the provider's *reported* charges and the profile's prices. It is not an absolute guarantee
of zero out-of-pocket cost: provider billing can differ from reported usage, and gateway budgets are soft.

The input bound is the UTF-8 byte length of the messages and tool definitions plus a fixed allowance for chat
formatting: byte-level tokenizers never produce more tokens than bytes, so the bound holds for every model, at the
price of over-reserving about threefold for English text. The ledger is a JSON-lines file under an exclusive file
lock, so concurrent threads and processes share one budget. It stores amounts and request sizes, never content.
"""

import fcntl
import hashlib
import json
import os
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .inference import InferenceProfile
from .mock import ProviderError, ProviderHTTPError
from .tool_client import generation_id

FORMAT_ALLOWANCE_TOKENS = 2_000       # tool-definition rendering and system framing the provider adds
PER_MESSAGE_ALLOWANCE_TOKENS = 16     # role and separator tokens per message
NEVER_BILLED_STATUSES = frozenset({400, 401, 402, 403, 404, 409, 413, 422, 429})
LEDGER_SCHEMA = "revenuescope-spend-ledger-4"   # 2 (A9): id, raise, resolve; 3 (A10): atomic halts, adjust, attempt;
#                                                4 (A11): one ledger per authorization, approved limits, amend
STATE_ENV = "REVENUESCOPE_STATE"


def state_dir(*, simulated: bool) -> Path:
    """The operator's local execution state: the exclusive lock and the spending ledgers (A11, I1). The test override
    ``REVENUESCOPE_STATE`` applies only to simulated endpoints (``.invalid`` hosts, which no provider can serve); real
    spending always uses ``~/.revenuescope``, so a changed environment cannot open a second ledger for an authorization."""
    override = os.environ.get(STATE_ENV)
    return Path(override) if simulated and override else Path.home() / ".revenuescope"


def ledger_path(authorization: str, *, simulated: bool) -> Path:
    """The one ledger of a spending authorization (A11, I1)."""
    if not isinstance(authorization, str) or not authorization:
        raise ValueError("A spending authorization reference is required")
    digest = hashlib.sha256(authorization.encode("utf-8")).hexdigest()
    return state_dir(simulated=simulated) / "ledgers" / f"{digest}.jsonl"
DISCREPANCY_TOLERANCE = 0.05


class SpendLimitReached(ProviderError):
    """The next request's worst-case cost does not fit the remaining approved budget; nothing was sent."""


class SpendDiscrepancy(SpendLimitReached):
    """A billed charge did not match the guard's bounds or prices. The charge is booked, the ledger is halted and the
    batch is interrupted; the request that produced it was sent (A9)."""


class LedgerHalted(RuntimeError):
    """The ledger is halted by a recorded discrepancy; no paid activity until an audited resolution (A10)."""


@dataclass(frozen=True)
class Prices:
    """USD per million tokens at the pinned provider, plus a fixed fee per billed request.

    ``long_context`` (optional) holds the prices that apply to a whole request from ``long_threshold`` prompt tokens.
    """
    input: float
    cached_input: float
    cache_write: float
    output: float
    per_request: float = 0.0
    long_threshold: int | None = None
    long_context: "Prices | None" = None

    @classmethod
    def from_profile(cls, profile: InferenceProfile, per_request: float = 0.0) -> "Prices":
        if profile.pricing is None:
            raise ValueError(f"Profile {profile.profile_id} has no pricing; a paid run needs the pinned provider's prices")
        base = {k: v for k, v in profile.pricing.items() if k != "long_context"}
        tier = profile.pricing.get("long_context")
        long_prices = None if tier is None else cls(
            **{k: v for k, v in tier.items() if k != "threshold"}, per_request=per_request)
        return cls(**base, per_request=per_request, long_threshold=None if tier is None else tier["threshold"],
                   long_context=long_prices)

    def at(self, prompt_tokens: int) -> "Prices":
        """The prices that apply to a request with this many prompt tokens."""
        if self.long_context is not None and prompt_tokens >= self.long_threshold:
            return self.long_context
        return self

    @property
    def max_input(self) -> float:
        return max(self.input, self.cache_write, self.cached_input)


def input_token_bound(body: dict) -> int:
    messages = body.get("messages") or []
    text = json.dumps([messages, body.get("tools") or []], ensure_ascii=False)
    return len(text.encode("utf-8")) + FORMAT_ALLOWANCE_TOKENS + PER_MESSAGE_ALLOWANCE_TOKENS * len(messages)


def output_limit(body: dict) -> int:
    value = body.get("max_completion_tokens", body.get("max_tokens"))
    if type(value) is not int or value < 1:
        raise ValueError("A guarded request must set its output limit")
    return value


def worst_case_usd(body: dict, prices: Prices) -> float:
    bound = input_token_bound(body)
    tier = prices.at(bound)
    return (bound * tier.max_input + output_limit(body) * tier.output) / 1e6 + tier.per_request


def _int(value: object) -> int | None:
    return value if type(value) is int and value >= 0 else None


def usage_cost_usd(response: dict, prices: Prices, *, caching: bool) -> float | None:
    """A conservative cost from reported usage, or None when the usage needed to price the request is missing.

    Uncached input is priced at the cache-write rate when caching is on and that rate is higher (chat completions do
    not always report cache writes separately). Reasoning tokens larger than the reported output are added on top,
    for providers that report them outside ``completion_tokens``.
    """
    usage = response.get("usage") if isinstance(response, dict) else None
    if not isinstance(usage, dict):
        return None
    prompt, completion = _int(usage.get("prompt_tokens")), _int(usage.get("completion_tokens"))
    if prompt is None or completion is None:
        return None
    details = usage.get("prompt_tokens_details") if isinstance(usage.get("prompt_tokens_details"), dict) else {}
    cached = min(_int(details.get("cached_tokens")) or 0, prompt)
    reasoning = _int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
                     if isinstance(usage.get("completion_tokens_details"), dict) else None) or 0
    output = completion + (reasoning if reasoning > completion else 0)
    tier = prices.at(prompt)
    uncached_rate = max(tier.input, tier.cache_write) if caching else tier.input
    return ((prompt - cached) * uncached_rate + cached * tier.cached_input + output * tier.output) / 1e6 \
        + tier.per_request


def reported_cost_usd(response: dict) -> float | None:
    usage = response.get("usage") if isinstance(response, dict) else None
    cost = usage.get("cost") if isinstance(usage, dict) else None
    return float(cost) if type(cost) in (int, float) and cost >= 0 else None


class SpendLedger:
    """A shared, file-locked budget: ``limit_usd`` overall, optionally ``scope_limits`` per model (A7.3, A9)."""

    def __init__(self, path: Path, *, limit_usd: float, scope_limits: dict[str, float] | None = None,
                 authorization: str | None = None):
        self._check_limits(limit_usd, scope_limits or {})
        self.path, self.limit_usd, self.scope_limits = Path(path), float(limit_usd), dict(scope_limits or {})
        self._thread_lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._locked() as handle:
            events = self._events(handle)
            opened = [e for e in events if e["event"] == "open"]
            if not opened:
                self.ledger_id = uuid4().hex
                self.authorization = authorization
                self._append(handle, {"event": "open", "schema": LEDGER_SCHEMA, "ledger_id": self.ledger_id,
                                      "authorization": authorization, "limit_usd": self.limit_usd,
                                      "scope_limits": self.scope_limits, "at": _now()})
                return
            if opened[0].get("schema") != LEDGER_SCHEMA:
                raise ValueError("This ledger predates A9; start a new ledger for a new approval")
            self.ledger_id, self.authorization = opened[0]["ledger_id"], opened[0]["authorization"]
            current = self._limits(events)
            if (current["limit_usd"], current["scope_limits"]) != (self.limit_usd, self.scope_limits):
                raise ValueError("This ledger's current limits differ; an authorized ledger's limits change only "
                                 "through its approval (an audited amend event)")
            if authorization is not None and authorization != self.authorization:
                raise ValueError("This ledger belongs to a different spending authorization")

    @staticmethod
    def _check_limits(limit_usd: float, scope_limits: dict) -> None:
        if not 0 < limit_usd < 1e6:
            raise ValueError("The spending limit must be a positive amount in USD")
        if any(not 0 < v <= limit_usd for v in scope_limits.values()):
            raise ValueError("Each model's share must be positive and within the overall limit")

    @staticmethod
    def _limits(events: list[dict]) -> dict:
        current = {}
        for e in events:
            if e["event"] in ("open", "raise", "amend"):
                current = {"limit_usd": float(e["limit_usd"]), "scope_limits": dict(e["scope_limits"])}
        return current

    @contextmanager
    def _locked(self):
        with self._thread_lock, self.path.open("a+", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                yield handle
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)

    @staticmethod
    def _events(handle) -> list[dict]:
        handle.seek(0)
        return [json.loads(line) for line in handle.read().splitlines() if line.strip()]

    @staticmethod
    def _append(handle, event: dict) -> None:
        handle.seek(0, os.SEEK_END)
        handle.write(json.dumps(event, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())

    @staticmethod
    def _state(events: list[dict]) -> dict:
        reserved, settled, adjusted = {}, {}, {}
        halted = None
        for e in events:
            if e["event"] == "reserve":
                reserved[e["id"]] = e
            elif e["event"] == "settle":
                settled[e["id"]] = e
            elif e["event"] == "adjust":
                adjusted[e["id"]] = adjusted.get(e["id"], 0.0) + e["usd"]
            elif e["event"] == "resolve":
                halted = None
            if e["event"] in ("settle", "adjust") and e.get("discrepancy"):
                halted = e
        committed, open_, scopes = 0.0, 0.0, {}
        for rid, r in reserved.items():
            amount = (settled[rid]["usd"] + adjusted.get(rid, 0.0)) if rid in settled else r["usd"]
            if rid in settled:
                committed += amount
            else:
                open_ += amount
            scopes[r["scope"]] = scopes.get(r["scope"], 0.0) + amount
        return {"committed_usd": committed, "open_usd": open_, "by_scope_usd": scopes,
                "requests": len(reserved), "unsettled": len(reserved) - len(settled.keys() & reserved.keys()),
                "halted": None if halted is None else {"reason": halted["discrepancy"]["reason"], "id": halted["id"],
                                                       "at": halted["at"]}}

    def state(self) -> dict:
        with self._locked() as handle:
            events = self._events(handle)
            return {"ledger_id": self.ledger_id, **self._limits(events), **self._state(events)}

    def spent_by(self, **match) -> float:
        """Committed and open USD for reservations whose association fields equal ``match`` (e.g. a run attempt)."""
        with self._locked() as handle:
            events = self._events(handle)
        settled = {e["id"]: e["usd"] for e in events if e["event"] == "settle"}
        return sum(settled.get(e["id"], e["usd"]) for e in events
                   if e["event"] == "reserve" and all(e.get(k) == v for k, v in match.items()))

    def resolve_discrepancy(self, *, reviewer: str, note: str) -> None:
        """Clear a halt after an audited review (A11, I3). Nothing is removed: every settled and adjusted charge stays
        committed, so resolving never discards historical spending."""
        if not reviewer or not note:
            raise ValueError("Resolving a billing discrepancy needs a reviewer and a note")
        with self._locked() as handle:
            self._append(handle, {"event": "resolve", "reviewer": reviewer, "note": note, "at": _now()})

    def reserve(self, scope: str, usd: float, meta: dict) -> str:
        with self._locked() as handle:
            events = self._events(handle)
            state = self._state(events)
            limits = self._limits(events)
            if state["halted"] is not None:
                raise SpendDiscrepancy("Spending guard: the ledger is halted by a billing discrepancy and needs an "
                                       "audited resolution; nothing was sent")
            limit, scopes = limits["limit_usd"], limits["scope_limits"]
            if scopes and scope not in scopes:          # A11 (I1): a model without an approved limit never spends
                raise SpendLimitReached(f"Spending guard: {scope} has no approved limit in this ledger; nothing was sent")
            total = state["committed_usd"] + state["open_usd"] + usd
            scope_total = state["by_scope_usd"].get(scope, 0.0) + usd
            scope_limit = scopes.get(scope)
            if total > limit or (scope_limit is not None and scope_total > scope_limit):
                raise SpendLimitReached(
                    f"Spending guard: a worst-case ${usd:.4f} request would bring {scope} to ${scope_total:.4f}"
                    f" and the run to ${total:.4f} (limits ${scope_limit if scope_limit is not None else limit:.2f}"
                    f" and ${limit:.2f}); nothing was sent")
            rid = uuid4().hex
            self._append(handle, {"event": "reserve", "id": rid, "scope": scope, "usd": usd, "at": _now(), **meta})
            return rid

    def settle(self, rid: str, usd: float, meta: dict, discrepancy: dict | None = None) -> None:
        """Book a charge. A discrepancy travels in the same single event, so the charge and the halt are atomic."""
        event = {"event": "settle", "id": rid, "usd": usd, "at": _now(), **meta}
        if discrepancy:
            event["discrepancy"] = discrepancy
        with self._locked() as handle:
            self._append(handle, event)

    def reconcile_charges(self, known: dict[str, float], *, source: str) -> dict:
        """Book provider-reported charges (by response ID) above what was settled (A11, I3).

        Every positive difference is booked as an ``adjust`` event, however small (accounting). A difference above the
        tolerance also carries a discrepancy in the same event, which halts the ledger (escalation). A charge for a
        response the ledger never settled is returned as ``unmatched`` and must be investigated. Returns
        ``{"adjustments", "discrepancies", "unmatched"}``."""
        adjustments, found, unmatched = [], [], []
        with self._locked() as handle:
            events = self._events(handle)
            by_response = {e["response_id"]: e for e in events if e["event"] == "settle" and e.get("response_id")}
            adjusted = {}
            for e in events:
                if e["event"] == "adjust":
                    adjusted[e["id"]] = adjusted.get(e["id"], 0.0) + e["usd"]
            for response_id, usd in sorted(known.items()):
                if type(usd) not in (int, float) or usd < 0:
                    raise ValueError("Known charges must be non-negative amounts; missing charges are not known")
                settled = by_response.get(response_id)
                if settled is None:
                    unmatched.append(response_id)
                    continue
                booked = settled["usd"] + adjusted.get(settled["id"], 0.0)
                difference = usd - booked
                if difference <= 1e-12:
                    continue
                event = {"event": "adjust", "id": settled["id"], "usd": difference, "response_id": response_id,
                         "booked_usd": booked, "provider_usd": usd, "source": source, "at": _now()}
                if difference > booked * DISCREPANCY_TOLERANCE + 1e-6:
                    event["discrepancy"] = {"reason": "provider_billing_exceeds_settlement", "booked_usd": booked,
                                            "provider_usd": usd, "source": source}
                    found.append({"response_id": response_id, **event["discrepancy"]})
                self._append(handle, event)
                adjusted[settled["id"]] = adjusted.get(settled["id"], 0.0) + difference
                adjustments.append({"response_id": response_id, "usd": difference})
        return {"adjustments": adjustments, "discrepancies": found, "unmatched": unmatched}

    def record_attempt(self, **evidence) -> None:
        """Producer evidence (A10): the hashes of a committed attempt's raw row and transcript."""
        with self._locked() as handle:
            self._append(handle, {"event": "attempt", "at": _now(), **evidence})

    def attempts(self, batch_id: str) -> list[dict]:
        with self._locked() as handle:
            return [e for e in self._events(handle) if e["event"] == "attempt" and e.get("batch_id") == batch_id]

    def record_resolution(self, **resolution) -> None:
        """An audited manual reconciliation of an uncertain attempt state (``runner/recovery.py``)."""
        with self._locked() as handle:
            self._append(handle, {"event": "resolution", "at": _now(), **resolution})

    @classmethod
    def for_approval(cls, path: Path, *, authorization: str, limit_usd: float, scope_limits: dict[str, float],
                     approval: dict) -> "SpendLedger":
        """Open (or create) a spending authorization's one ledger with exactly the approved limits (A11, I1). A limit
        for every model is required. When the approval's limits differ from the ledger's current ones, an ``amend``
        event records the change and the approval that made it; every charge and reservation is kept."""
        scope_limits = {str(k): float(v) for k, v in (scope_limits or {}).items()}
        if not scope_limits:
            raise ValueError("An authorized ledger needs an approved limit for every model")
        cls._check_limits(limit_usd, scope_limits)
        ledger = cls.__new__(cls)
        ledger.path, ledger._thread_lock = Path(path), threading.Lock()
        ledger.path.parent.mkdir(parents=True, exist_ok=True)
        with ledger._locked() as handle:
            events = ledger._events(handle)
            opened = [e for e in events if e["event"] == "open"]
            if not opened:
                ledger.ledger_id = uuid4().hex
                ledger._append(handle, {"event": "open", "schema": LEDGER_SCHEMA, "ledger_id": ledger.ledger_id,
                                        "authorization": authorization, "limit_usd": float(limit_usd),
                                        "scope_limits": scope_limits, "approval": approval, "at": _now()})
            else:
                if opened[0].get("schema") != LEDGER_SCHEMA:
                    raise ValueError("This ledger predates A11; an authorization's ledger is created by its approval")
                if opened[0].get("authorization") != authorization:
                    raise ValueError("This ledger belongs to a different spending authorization")
                ledger.ledger_id = opened[0]["ledger_id"]
                current = cls._limits(events)
                if (current["limit_usd"], current["scope_limits"]) != (float(limit_usd), scope_limits):
                    ledger._append(handle, {"event": "amend", "limit_usd": float(limit_usd),
                                            "scope_limits": scope_limits, "previous": current, "approval": approval,
                                            "at": _now()})
        ledger.authorization, ledger.limit_usd, ledger.scope_limits = authorization, float(limit_usd), scope_limits
        return ledger

    @classmethod
    def open_existing(cls, path: Path) -> "SpendLedger":
        """Open a ledger with its current limits, for verification; never creates one."""
        path = Path(path)
        events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not events or events[0].get("event") != "open":
            raise ValueError("Not a spending ledger")
        limits = cls._limits(events)
        return cls(path, limit_usd=limits["limit_usd"], scope_limits=limits["scope_limits"] or None)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class GuardedTransport:
    """Wraps a transport so every request is reserved, sent, and settled in ``ledger`` under ``scope``.

    ``context`` (batch, run and attempt) is recorded with every reservation and settlement, with a per-transport
    turn counter, so spending stays attributable after an interruption discards the work (A9)."""

    def __init__(self, transport, ledger: SpendLedger, profile: InferenceProfile, *, per_request_usd: float = 0.0,
                 context: dict | None = None):
        self._transport, self.ledger, self.profile = transport, ledger, profile
        self.prices = Prices.from_profile(profile, per_request_usd)
        self.caching = bool(profile.gateway_options and profile.gateway_options.get("caching"))
        self.context = dict(context or {})
        self.turn = 0

    def __call__(self, body: dict) -> dict:
        if body.get("model") != self.profile.model_id:
            raise ValueError("The guarded request names a different model than its profile")
        reserve = worst_case_usd(body, self.prices)
        association = {**self.context, "turn": self.turn}
        self.turn += 1
        rid = self.ledger.reserve(self.profile.model_id, reserve, {
            "input_bound": input_token_bound(body), "output_limit": output_limit(body),
            "profile_sha256": self.profile.sha256, **association})
        try:
            response = self._transport(body)
        except ProviderHTTPError as exc:
            billed = exc.status not in NEVER_BILLED_STATUSES
            self.ledger.settle(rid, reserve if billed else 0.0, {"outcome": f"http_{exc.status}", **association})
            raise
        except BaseException as exc:
            self.ledger.settle(rid, reserve, {"outcome": type(exc).__name__, **association})
            raise
        computed = usage_cost_usd(response, self.prices, caching=self.caching)
        reported = reported_cost_usd(response)
        known = [x for x in (computed, reported) if x is not None]
        actual = max(known) if known else reserve       # a reported charge always counts (A9)
        usage = response.get("usage") if isinstance(response, dict) and isinstance(response.get("usage"), dict) else {}
        reason = None
        if actual > reserve * (1 + 1e-9):
            reason = "charge_exceeds_reservation"
        elif computed is not None and reported is not None and reported > computed * (1 + DISCREPANCY_TOLERANCE) + 1e-6:
            reason = "reported_charge_exceeds_profile_prices"
        self.ledger.settle(rid, actual, {
            "outcome": "response", "computed_usd": computed, "reported_usd": reported,
            "prompt_tokens": _int(usage.get("prompt_tokens")), "completion_tokens": _int(usage.get("completion_tokens")),
            "response_id": generation_id(response), **association},
            discrepancy={"reason": reason, "reserved_usd": reserve} if reason else None)
        if reason:
            raise SpendDiscrepancy(f"Spending guard: {reason.replace('_', ' ')}; the charge was booked and the ledger "
                                   "is halted until an audited resolution")
        return response
