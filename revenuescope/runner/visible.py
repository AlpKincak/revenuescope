"""Index rendered application records shared by conditions A and B."""

from collections.abc import Iterable, Mapping

APPS = ("crm", "slack", "finance")
_RECORD_FIELDS = {"record_id", "app", "record_type", "title", "text", "fields", "created_at"}


def group_visible_records(
    records: Iterable[Mapping[str, object]],
) -> dict[str, dict[str, dict]]:
    apps: dict[str, dict[str, dict]] = {app: {} for app in APPS}
    for record in records:
        if record.keys() - _RECORD_FIELDS:
            raise ValueError("Expected only visible source-record fields")
        app = record.get("app")
        record_id = record.get("record_id")
        if not isinstance(app, str) or app not in apps:
            raise ValueError("Unknown application in visible record")
        if not isinstance(record_id, str) or not record_id.startswith(f"{app}:"):
            raise ValueError("Visible record ID must match its application")
        if record_id in apps[app]:
            raise ValueError(f"Duplicate visible record ID: {record_id}")
        apps[app][record_id] = dict(record)
    return apps
