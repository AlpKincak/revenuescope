"""Credential-free transport fixtures for runner development."""

import json
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProviderResponse:
    submission_raw: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    elapsed_ms: int | None = None
    cost_usd: int | None = 0
    finish_reason: str | None = None


class ProviderError(Exception):
    """The provider could not return a model response."""


class ProviderTimeout(ProviderError):
    """The provider transport exceeded its timeout."""


class ProviderHTTPError(ProviderError):
    """The provider answered with an HTTP error status (kept so the spending guard can tell rejected from billed)."""

    def __init__(self, status: int):
        super().__init__(f"Provider HTTP status {status}")
        self.status = status


class ToolBudgetExhausted(Exception):
    """A tool-driven run consumed its allowed calls before submitting."""


class Provider(Protocol):
    def run(self, prompt: str) -> ProviderResponse: ...


class MockProvider:
    CASES = ("correct", "equal-total-wrong-scope", "malformed", "provider-error")

    def __init__(self, case: str, *, condition: str = "B"):
        if case not in self.CASES:
            raise ValueError(f"Unknown mock case: {case}")
        if condition not in ("B", "C"):
            raise ValueError(f"Unsupported Atlas mock condition: {condition}")
        self.case = case
        self.condition = condition

    def run(self, prompt: str) -> ProviderResponse:
        if self.case == "provider-error":
            raise ProviderError("Simulated provider error")
        if self.case == "malformed":
            return ProviderResponse('{"included_record_ids":')

        deals = (1,) if self.case == "correct" else (3, 4)
        if self.condition == "B":
            record_ids = evidence_ids = [f"crm:opp_{deal:03d}" for deal in deals]
        else:
            record_ids = [f"D{deal:03d}" for deal in deals]
            evidence_ids = [f"oracle:rec_d{deal:03d}" for deal in deals]
        return ProviderResponse(json.dumps({
            "included_record_ids": record_ids,
            "total_usd_cents": 12000000,
            "evidence_record_ids": evidence_ids,
            "task_relevant_relationships": [],
        }))
