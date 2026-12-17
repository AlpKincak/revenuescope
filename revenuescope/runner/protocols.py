"""Condition A protocol per dataset version (ADR-0006 for v0.1.1; ADR-0007 for v0.2).

A protocol fixes what every Condition A cell of a dataset version shares: the search policy, the retrieval cap, the
submission attempts and the application description used in tool definitions and the environment card.

* ``v0.1.1``: ``strict-and-v1``, 30 calls, the original card. This is the default everywhere, so legacy runs, bundles
  and hashes are unchanged.
* ``v0.2``: ``strict-and-v2`` (no result limit). The cap, the application description, the record format and the
  token budgets come from ``datasets/v0.2/protocol.json``. The cap is set by the ADR-0007 P-7 rule on the final worlds;
  the record format is ``tables-v1`` (ADR-0007, A1), used alike in A's tool results and in the B and C prompts.

Fields added after v0.1.1 (``record_format``, ``token_budgets``) appear in ``config()`` only when they differ from the
v0.1.1 values, so every v0.1.1 hash and recorded configuration is unchanged.
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .encoding import check_format
from .search import POLICIES, STRICT_AND_V1, SearchPolicy
from .tools import RETRIEVAL_BUDGET, SUBMISSION_ATTEMPTS, environment_card, tool_specs, tool_specs_sha256

REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class DatasetProtocol:
    dataset: str
    policy: SearchPolicy
    max_retrieval_calls: int
    app_contents: dict | None = None        # None = the v0.1.1 description
    max_submissions: int = SUBMISSION_ATTEMPTS
    cap_status: str = "fixed"
    record_format: str = "json"
    token_budgets: dict | None = None       # v0.2: per-request and cumulative token floors for inference profiles

    def __post_init__(self):
        check_format(self.record_format)

    @property
    def limits(self) -> dict:
        return {"max_retrieval_calls": self.max_retrieval_calls, "max_submissions": self.max_submissions,
                "max_turns": self.max_retrieval_calls + 10}

    def tool_specs(self) -> list[dict]:
        return tool_specs(self.max_retrieval_calls, self.policy, self.app_contents, self.record_format)

    def tool_specs_sha256(self) -> str:
        return tool_specs_sha256(self.max_retrieval_calls, self.policy, self.app_contents, self.record_format)

    def environment_card(self) -> str:
        return environment_card(self.max_retrieval_calls, self.policy, self.app_contents, self.record_format)

    def config(self) -> dict:
        config = {"dataset": self.dataset, "search_policy": self.policy.policy_id,
                  "search_policy_sha256": self.policy.sha256, "limits": self.limits, "app_contents": self.app_contents,
                  "cap_status": self.cap_status}
        if self.record_format != "json":
            config["record_format"] = self.record_format
        if self.token_budgets is not None:
            config["token_budgets"] = self.token_budgets
        return config

    @property
    def sha256(self) -> str:
        return hashlib.sha256(json.dumps(self.config(), sort_keys=True).encode("utf-8")).hexdigest()


LEGACY = DatasetProtocol("v0.1.1", STRICT_AND_V1, RETRIEVAL_BUDGET)


def load_protocol(dataset: str = "v0.1.1", repo_root: Path = REPO_ROOT) -> DatasetProtocol:
    if dataset == "v0.1.1":
        return LEGACY
    if dataset != "v0.2":
        raise ValueError(f"Unknown dataset version {dataset!r}")
    data = json.loads((repo_root / "datasets" / "v0.2" / "protocol.json").read_text(encoding="utf-8"))
    if data.get("dataset") != "v0.2" or data.get("search_policy") not in POLICIES:
        raise ValueError("datasets/v0.2/protocol.json is not a v0.2 protocol")
    cap = data["max_retrieval_calls"]
    if type(cap) is not int or cap < 5 or cap % 5:
        raise ValueError("The v0.2 cap must be a positive multiple of 5 (ADR-0007, P-7)")
    return DatasetProtocol("v0.2", POLICIES[data["search_policy"]], cap, dict(data["app_contents"]),
                           cap_status=data["cap_status"], record_format=data.get("record_format", "json"),
                           token_budgets=data.get("token_budgets"))


def protocol_from_config(config: dict | None) -> DatasetProtocol:
    """Rebuild a protocol from a cell's or manifest's recorded configuration (``None`` = v0.1.1)."""
    if config is None:
        return LEGACY
    policy = POLICIES[config["search_policy"]]
    if policy.sha256 != config["search_policy_sha256"]:
        raise ValueError("The recorded search policy does not match this runner's implementation")
    protocol = DatasetProtocol(config["dataset"], policy, config["limits"]["max_retrieval_calls"],
                               config.get("app_contents"), config["limits"]["max_submissions"],
                               config.get("cap_status", "fixed"), config.get("record_format", "json"),
                               config.get("token_budgets"))
    if protocol.limits != config["limits"]:
        raise ValueError("The recorded limits are inconsistent")
    return protocol
