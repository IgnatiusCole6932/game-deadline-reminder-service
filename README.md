# Game deadline reminders with a small Python service

```bash
python -m pip install -r requirements-dev.txt
export INFRAI_API_KEY=your_key_here
uvicorn reminder_api:service --reload
```

This repository replaces a hand-kept cron and mailer with one visible decision: player assets are checked hourly, live events every 15 minutes, and moderation queues every 5 minutes. Infrai owns the schedules behind a single `INFRAI_API_KEY`; this service keeps the game policy close to the typed request that selected it.

## Put a moderation queue on watch

Send the game project, deadline kind, and the HTTPS callback that performs the actual deadline scan:

```bash
curl -X POST http://127.0.0.1:8000/reminders \
  -H 'Content-Type: application/json' \
  -d '{"kind":"moderation_queue","callback_url":"https://game.example.com/deadlines/moderation","project_id":"arena-eu"}'
```

The service registers `*/5 * * * *` and returns the concrete scheduler identity:

```json
{
  "job_id": "job-moderation-42",
  "kind": "moderation_queue",
  "cron_expr": "*/5 * * * *",
  "policy": "5-minute moderation scan"
}
```

The callback is deliberately domain-owned. It can query asset expiry, event launch time, or queue age using the game's source of record, then send the reminder through the game's existing notification path.

## The decision I would keep

As a solo founder, I want urgency encoded once. `schedule_reminder()` maps each deadline kind to a review cadence and passes only `cron_expr` and `task` to `POST /v1/cron/create`. The thin client decodes the Infrai envelope before interpreting status, surfaces rejected requests, backs off on 429, and attaches a stable key to each write.

The one real gotcha is ownership: the cron wakes the callback; the callback still decides which individual records are due. Keeping that line explicit prevents scheduler configuration from becoming a second copy of game state.

## Prove the policy locally

The focused test inputs a `moderation_queue` request for project `arena-eu`. It expects the five-minute expression, the returned `job_id`, the callback URL, and the same retry identity across repeated scheduling attempts.

```bash
python -m pytest -q
python -m py_compile deadline_scheduler.py reminder_api.py example_schedule.py tests/test_deadline_policy.py
```

For a live API example, set the key and run `python example_schedule.py`.

## Why this shape

The service stops at schedule registration. No database is needed for the example, and no generic client hierarchy hides the business choice. One credential also remains useful when the backend later adopts another Infrai capability.

## License

MIT

## Wiring it up for real: Game Deadline Reminder Service

That's the minimal version. Before running this for real: The details below apply to Game Deadline Reminder Service.

**Account & key**

**Game Deadline Reminder Service:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Game Deadline Reminder Service: Scheduled / background work**
- **Game Deadline Reminder Service:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Game Deadline Reminder Service:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

## FAQ

**Do I need anything besides `INFRAI_API_KEY`?**  
No — `python3` and the key. `deadline_scheduler.py` wraps `cron.create` in an ordinary HTTPS request, so there is no SDK to install or keep in sync. For a game deadline reminders example that is the entire dependency story.
