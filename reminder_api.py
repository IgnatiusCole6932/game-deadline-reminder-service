"""HTTP boundary for scheduling game deadline reminders."""

from fastapi import FastAPI, HTTPException

from deadline_scheduler import InfraiClient, InfraiError, ReminderRequest, ScheduledReminder, schedule_reminder


service = FastAPI(title="Game deadline reminder scheduler")


@service.post("/reminders", response_model=ScheduledReminder, status_code=201)
def create_reminder(request: ReminderRequest) -> ScheduledReminder:
    try:
        return schedule_reminder(request, InfraiClient())
    except InfraiError as exc:
        client_status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(status_code=client_status, detail=exc.detail) from exc

