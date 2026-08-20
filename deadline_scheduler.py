"""Domain policy and Infrai cron registration for game backend deadlines."""

from __future__ import annotations

import hashlib
import os
import time
from enum import Enum
from typing import Any, Callable

import requests
from pydantic import BaseModel, Field, HttpUrl


BASE_URL = "https://api.infrai.cc"


class DeadlineKind(str, Enum):
    PLAYER_ASSET = "player_asset"
    LIVE_EVENT = "live_event"
    MODERATION_QUEUE = "moderation_queue"


class ReminderRequest(BaseModel):
    kind: DeadlineKind
    callback_url: HttpUrl
    project_id: str = Field(min_length=1, max_length=80)


class ScheduledReminder(BaseModel):
    job_id: str
    kind: DeadlineKind
    cron_expr: str
    policy: str


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status_code: int) -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status_code = status_code


class InfraiClient:
    """Small REST client; one environment credential covers the cron call."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
        max_attempts: int = 4,
    ) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.sleep = sleep
        self.max_attempts = max_attempts

    def create_cron(self, cron_expr: str, task: str, idempotency_key: str) -> dict[str, Any]:
        for attempt in range(self.max_attempts):
            response = requests.request(
                method="POST",
                url=f"{BASE_URL}/v1/cron/create",
                json={"cron_expr": cron_expr, "task": task},
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Idempotency-Key": idempotency_key,
                },
                timeout=20,
            )
            try:
                envelope = response.json()
            except requests.exceptions.JSONDecodeError:
                response.raise_for_status()
                raise RuntimeError("Response envelope could not be decoded")

            if response.status_code >= 500:
                response.raise_for_status()

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if response.status_code == 429 and attempt + 1 < self.max_attempts:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else float(2**attempt)
                    self.sleep(delay)
                    continue
                raise InfraiError(
                    str(error.get("code") or "request rejected"),
                    error,
                    response.status_code,
                )

            return envelope.get("data") or {}

        raise RuntimeError("Retry attempts exhausted")


POLICIES: dict[DeadlineKind, tuple[str, str]] = {
    DeadlineKind.PLAYER_ASSET: ("0 * * * *", "hourly asset deadline scan"),
    DeadlineKind.LIVE_EVENT: ("*/15 * * * *", "15-minute live event scan"),
    DeadlineKind.MODERATION_QUEUE: ("*/5 * * * *", "5-minute moderation scan"),
}


def schedule_reminder(request: ReminderRequest, client: InfraiClient) -> ScheduledReminder:
    """Apply the deadline policy and register its callback schedule."""
    cron_expr, policy = POLICIES[request.kind]
    identity = f"{request.project_id}:{request.kind.value}:{request.callback_url}"
    idempotency_key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    data = client.create_cron(cron_expr, str(request.callback_url), idempotency_key)
    return ScheduledReminder(
        job_id=str(data["job_id"]),
        kind=request.kind,
        cron_expr=cron_expr,
        policy=policy,
    )
