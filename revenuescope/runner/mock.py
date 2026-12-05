"""Credential-free transport fixtures for runner development."""

import json
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProviderResponse:
    submission_raw: str


class ProviderError(Exception):
    """The provider could not return a model response."""


class Provider(Protocol):
    def run(self, objective: str) -> ProviderResponse: ...


class MockProvider:
    CASES = ("correct", "equal-total-wrong-scope", "malformed", "provider-error")

    def __init__(self, case: str):
        if case not in self.CASES:
            raise ValueError(f"Unknown mock case: {case}")
        self.case = case

    def run(self, objective: str) -> ProviderResponse:
        if self.case == "provider-error":
            raise ProviderError("Simulated provider error")
        if self.case == "malformed":
            return ProviderResponse('{"included_record_ids":')

        record_ids = (
            ["crm:opp_001"] if self.case == "correct" else ["crm:opp_003", "crm:opp_004"]
        )
        return ProviderResponse(json.dumps({
            "included_record_ids": record_ids,
            "total_usd_cents": 12000000,
            "evidence_record_ids": record_ids,
            "task_relevant_relationships": [],
        }))
