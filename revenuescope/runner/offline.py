"""Exercise runner behavior with in-process mocks only."""

import json
from collections.abc import Callable, Iterable, Mapping

from .attempt_store import AttemptStore, next_attempt_index
from .conditions import PreparedCondition, PublicTask, build_condition_a
from .environment import SearchSession
from .mock import MockProvider, ProviderResponse, ToolBudgetExhausted
from .records import run_condition_attempt
from .schedule import ScheduledRun, logical_run_id


def run_mock_search_attempt(
    task: PublicTask,
    visible_records: Iterable[Mapping[str, object]],
    drive_tools: Callable[[str, SearchSession], None],
    *,
    max_tool_calls: int,
    batch_id: str,
    model_id: str,
) -> dict:
    """Exercise condition A against an injected offline mock interaction."""
    session = SearchSession(visible_records, max_tool_calls=max_tool_calls)

    class SearchMock:
        def run(self, prompt: str) -> ProviderResponse:
            drive_tools(prompt, session)
            if session.budget_exhausted:
                raise ToolBudgetExhausted("Tool-call limit reached before submission")
            answer = session.submission
            return ProviderResponse("" if answer is None else json.dumps(answer))

    return run_condition_attempt(
        SearchMock(), build_condition_a(task), batch_id=batch_id, model_id=model_id,
        trace_snapshot=lambda: session.trace,
    )


def run_mock_batch(
    batch_id: str,
    schedule: Iterable[ScheduledRun],
    prepared: Mapping[tuple[str, str], PreparedCondition],
    store: AttemptStore,
    case_for_attempt: Callable[[ScheduledRun, int], str] | None = None,
    *,
    max_provider_retries: int,
) -> list[dict]:
    """Resume a sequential mock B/C batch and return its terminal rows."""
    terminal_rows = []
    for run in schedule:
        context = prepared[run.task_id, run.condition]
        expected_id = logical_run_id(
            batch_id, context.task.task_id, run.model_id, context.condition, run.repeat_index
        )
        if expected_id != run.run_id or context.condition == "A":
            raise ValueError("Prepared B/C condition does not match scheduled run")
        attempts = store.attempts(run.run_id)
        attempt = next_attempt_index(attempts, max_provider_retries=max_provider_retries)
        while attempt is not None:
            if case_for_attempt is not None:
                provider = MockProvider(case_for_attempt(run, attempt), condition=run.condition)
            elif run.model_id == "mock:atlas-direct":
                if run.task_id != "dev_atlas_001_t02":
                    raise ValueError("The atlas-direct mock requires Atlas task t02")
                provider = MockProvider("correct", condition=run.condition)
            else:
                provider = EmptyMock()
            row = run_condition_attempt(
                provider, context, batch_id=batch_id, model_id=run.model_id,
                repeat_index=run.repeat_index, attempt_index=attempt,
            )
            store.write(row)
            attempts.append(row)
            attempt = next_attempt_index(attempts, max_provider_retries=max_provider_retries)
        terminal_rows.append(attempts[-1])
    return terminal_rows


class EmptyMock:
    """Exercise an export's transport with an empty, schema-valid submission."""

    def run(self, prompt: str) -> ProviderResponse:
        return ProviderResponse(json.dumps({
            "included_record_ids": [],
            "total_usd_cents": 0,
            "evidence_record_ids": [],
            "task_relevant_relationships": [],
        }))
