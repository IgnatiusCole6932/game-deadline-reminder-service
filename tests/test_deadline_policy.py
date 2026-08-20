from typing import Any

from deadline_scheduler import DeadlineKind, ReminderRequest, schedule_reminder


class RecordingClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str]] = []

    def create_cron(self, cron_expr: str, task: str, idempotency_key: str) -> dict[str, Any]:
        self.calls.append((cron_expr, task, idempotency_key))
        return {"job_id": "job-moderation-42"}


def test_moderation_deadline_gets_the_tightest_scan_and_stable_retry_key() -> None:
    request = ReminderRequest(
        kind=DeadlineKind.MODERATION_QUEUE,
        callback_url="https://game.example.com/deadlines/moderation",
        project_id="arena-eu",
    )
    client = RecordingClient()

    first = schedule_reminder(request, client)  # type: ignore[arg-type]
    second = schedule_reminder(request, client)  # type: ignore[arg-type]

    assert first.job_id == "job-moderation-42"
    assert first.cron_expr == "*/5 * * * *"
    assert first.policy == "5-minute moderation scan"
    assert client.calls[0][0:2] == (
        "*/5 * * * *",
        "https://game.example.com/deadlines/moderation",
    )
    assert client.calls[0][2] == client.calls[1][2]
