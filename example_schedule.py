"""Register one moderation deadline reminder from the command line."""

from deadline_scheduler import InfraiClient, ReminderRequest, schedule_reminder


def main() -> None:
    request = ReminderRequest(
        kind="moderation_queue",
        callback_url="https://game.example.com/deadlines/moderation",
        project_id="arena-eu",
    )
    result = schedule_reminder(request, InfraiClient())
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
